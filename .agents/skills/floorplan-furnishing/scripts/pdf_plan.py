"""Render an explicitly selected PDF page to a PNG for manual plan registration."""
import argparse
from contextlib import closing
import io
import json
import math
from pathlib import Path


def _image_box(sheet, image_type):
    images = list(sheet.get_objects(filter=[image_type]))
    if len(images) != 1:
        raise ValueError(f"本页找到 {len(images)} 张图片，不能确定唯一户型图。请导出完整页。")
    image = images[0]
    if image.level:
        raise ValueError("图片嵌套在组合图元中，无法确认其边界。请导出完整页。")
    left, bottom, right, top = sheet.get_bbox()
    a, b, c, d = image.get_bounds()
    x0, y0 = max(a, left), max(b, bottom)
    x1, y1 = min(c, right), min(d, top)
    if x1 <= x0 or y1 <= y0 or (x1-x0)*(y1-y0) < (right-left)*(top-bottom)/4:
        raise ValueError("单图可见范围不足整页四分之一，可能是图标。请导出完整页。")
    return (x0, y0, x1, y1)


def _render_scale(sheet, rotation, width):
    """PDFium rounds both axes up. Prefer the nearest height if width is preserved."""
    x, y = sheet.get_size()
    if rotation in (90, 270):
        x, y = y, x
    if not (x > 0 and y > 0 and math.isfinite(x) and math.isfinite(y)):
        raise ValueError("PDF 页面尺寸无效。")
    h = max(1, round(width*y/x))
    scale = math.nextafter(min(width/x, h/y), 0)
    if math.ceil(scale*x) != width:
        scale = math.nextafter(width/x, 0)
    if width * math.ceil(scale*y) > 64_000_000:
        raise ValueError("输出超过 6400 万像素，请调低宽度后重试。")
    return scale


def export_page(pdf_path: Path, dest: Path, page: int, rotation: int = 0,
                width: int = 1800, image_only: bool = False) -> dict:
    """Use 1-based pages and a clockwise rotation relative to the visible page."""
    pdf_path, dest = Path(pdf_path), Path(dest)
    if not pdf_path.is_file():
        raise ValueError(f"找不到 PDF 文件 {pdf_path}")
    if dest.suffix.lower() != ".png" or dest.exists() or dest.is_symlink():
        raise ValueError("请为导出指定一个尚不存在的 PNG 文件。")
    if type(page) is not int or page < 1:
        raise ValueError("PDF 页码从 1 开始。")
    if rotation not in (0, 90, 180, 270):
        raise ValueError("顺时针旋转角度可选 0、90、180、270。")
    if type(width) is not int or not (1 <= width <= 32768):
        raise ValueError("导出宽度须在 1 到 32768 像素之间。")
    try:
        import pypdfium2 as pdf
        from PIL import Image
    except ImportError as exc:
        raise ImportError('PDF 导出需要 python -m pip install "pypdfium2>=5,<6" pillow') from exc

    try:
        with pdf.PdfDocument(pdf_path) as doc:
            if page > len(doc):
                raise ValueError(f"PDF 共 {len(doc)} 页，无法读取第 {page} 页。")
            with closing(doc[page-1]) as sheet:
                if image_only:
                    # Only change the in-memory viewport. Preserve the original PDF.
                    sheet.set_cropbox(*_image_box(sheet, pdf.raw.FPDF_PAGEOBJ_IMAGE))
                info = dict(page=page, page_count=len(doc), image_only=image_only,
                            page_rotation=sheet.get_rotation(), clockwise=rotation,
                            bounds_pdf=list(sheet.get_bbox()))
                scale = _render_scale(sheet, rotation, width)
                with closing(sheet.render(scale=scale, rotation=rotation)) as bitmap:
                    with bitmap.to_pil() as image, io.BytesIO() as stream:
                        if image.width != width:
                            raise ValueError("渲染宽度与目标不一致，请检查页面尺寸。")
                        info.update(width=image.width, height=image.height)
                        image.save(stream, format="PNG")
                        data = stream.getvalue()
    except pdf.PdfiumError as exc:
        raise ValueError(f"PDF 读取失败，请核对页面是否加密或损坏。{exc}") from exc

    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as fp:
        fp.write(data)
    return dict(info, output=dest.name)


def main():
    parser = argparse.ArgumentParser(description="导出 PDF 户型图，供原图叠合与标定")
    parser.add_argument("pdf_path", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--page", type=int, required=True, help="文件页码，从 1 开始")
    parser.add_argument("--rotation", type=int, choices=[0, 90, 180, 270], default=0,
                        help="在页面显示方向上顺时针旋转的角度")
    parser.add_argument("--width", type=int, default=1800, help="旋转后宽度，单位像素")
    parser.add_argument("--image-only", action="store_true", help="仅取单一大图的可见范围")
    try:
        print(json.dumps(export_page(**vars(parser.parse_args())), ensure_ascii=False, indent=2))
    except (ImportError, ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
