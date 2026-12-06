import os
import shutil
import subprocess
import tempfile
from typing import Any, Dict, List, Optional

import pymupdf


def find_tesseract_binary() -> Optional[str]:
    env_cmd = os.getenv("TESSERACT_CMD", "").strip()
    if env_cmd and os.path.exists(env_cmd):
        return env_cmd
    found = shutil.which("tesseract")
    if found:
        return found
    for candidate in [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        os.path.join(os.getenv("LOCALAPPDATA", ""), "Programs", "Tesseract-OCR", "tesseract.exe"),
    ]:
        if candidate and os.path.exists(candidate):
            return candidate
    return None


def _windows_native_ocr(image_path: str) -> str:
    """Fallback using Windows built-in WinRT OCR when tesseract.exe is not installed."""
    if os.name != "nt":
        return ""
    escaped = image_path.replace("'", "''")
    ps_script = (
        "Add-Type -AssemblyName System.Runtime.WindowsRuntime; "
        "$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | "
        "Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]; "
        "function Await($WinRtTask, $ResultType) { "
        "$asTask = $asTaskGeneric.MakeGenericMethod($ResultType); "
        "$netTask = $asTask.Invoke($null, @($WinRtTask)); "
        "$netTask.Wait(-1) | Out-Null; $netTask.Result } "
        "[Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime] | Out-Null; "
        "[Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime] | Out-Null; "
        "[Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime] | Out-Null; "
        f"$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync('{escaped}')) ([Windows.Storage.StorageFile]); "
        "$stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream]); "
        "$decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder]); "
        "$bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap]); "
        "$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages(); "
        "if ($null -eq $engine) { exit 0 }; "
        "$result = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult]); "
        "Write-Output $result.Text"
    )
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        capture_output=True,
        text=True,
        timeout=30,
    )
    return (proc.stdout or "").strip() if proc.returncode == 0 else ""


def ocr_image_file(image_path: str) -> Dict[str, Any]:
    """Runs Tesseract OCR (via pytesseract or direct tesseract CLI) or Windows native OCR fallback."""
    tess_bin = find_tesseract_binary()
    if tess_bin:
        try:
            import pytesseract
            from PIL import Image

            pytesseract.pytesseract.tesseract_cmd = tess_bin
            with Image.open(image_path) as img:
                text = pytesseract.image_to_string(img).strip()
            return {"text": text, "engine": "tesseract_ocr", "tesseract_installed": True}
        except Exception:
            try:
                proc = subprocess.run(
                    [tess_bin, image_path, "stdout"],
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                if proc.returncode == 0 and proc.stdout.strip():
                    return {"text": proc.stdout.strip(), "engine": "tesseract_ocr_cli", "tesseract_installed": True}
            except Exception:
                pass
            fallback_text = _windows_native_ocr(image_path)
            return {
                "text": fallback_text,
                "engine": "windows_ocr_fallback" if fallback_text else "error",
                "tesseract_installed": True,
            }

    win_text = _windows_native_ocr(image_path)
    return {
        "text": win_text,
        "engine": "windows_ocr_fallback (tesseract-ready)",
        "tesseract_installed": False,
    }


def extract_text_with_ocr(file_path: str, filename: str) -> Dict[str, Any]:
    """Extracts text from PDF (with OCR on scanned pages) or image files."""
    ext = os.path.splitext(filename)[1].lower()
    pages: List[Dict[str, Any]] = []
    engine_used = "embedded_text"

    if ext == ".pdf":
        with pymupdf.open(file_path) as doc:
            for idx, page in enumerate(doc, start=1):
                txt = (page.get_text() or "").strip()
                if txt:
                    pages.append({"page": idx, "text": txt, "method": "embedded"})
                else:
                    pix = page.get_pixmap(dpi=200)
                    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                        tmp_path = tmp.name
                    try:
                        pix.save(tmp_path)
                        ocr_res = ocr_image_file(tmp_path)
                        engine_used = ocr_res["engine"]
                        if ocr_res["text"]:
                            pages.append({"page": idx, "text": ocr_res["text"], "method": ocr_res["engine"]})
                    finally:
                        if os.path.exists(tmp_path):
                            os.remove(tmp_path)
    else:
        ocr_res = ocr_image_file(file_path)
        engine_used = ocr_res["engine"]
        if ocr_res["text"]:
            pages.append({"page": 1, "text": ocr_res["text"], "method": ocr_res["engine"]})

    full_text = "\n\n".join(f"--- Page {p['page']} ---\n{p['text']}" if len(pages) > 1 else p["text"] for p in pages)
    return {
        "filename": filename,
        "engine": engine_used,
        "tesseract_installed": bool(find_tesseract_binary()),
        "pages": pages,
        "text": full_text.strip(),
    }
