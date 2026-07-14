from __future__ import annotations

from pathlib import Path
from zipfile import ZipFile
import shutil
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
THESIS = ROOT / "docs" / "thesis" / "\u4f55\u6768\u6bd5\u4e1a\u8bba\u6587.docx"
NS_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_PR = "http://schemas.openxmlformats.org/package/2006/relationships"
ET.register_namespace("w", NS_W)
ET.register_namespace("r", NS_R)


def qn(ns: str, tag: str) -> str:
    return f"{{{ns}}}{tag}"


def main() -> None:
    temp = THESIS.with_name(f"{THESIS.stem}_sectpr.tmp")
    with ZipFile(THESIS) as zin:
        rels = ET.fromstring(zin.read("word/_rels/document.xml.rels"))
        rel_to_target = {
            rel.attrib["Id"]: rel.attrib["Target"]
            for rel in rels.findall(f"{{{NS_PR}}}Relationship")
        }
        target_to_rel = {v: k for k, v in rel_to_target.items()}
        header_blank = target_to_rel["header1.xml"]
        header_first = target_to_rel["header4.xml"]

        doc = ET.fromstring(zin.read("word/document.xml"))
        sect = doc.find(f".//{qn(NS_W, 'sectPr')}")
        for node in list(sect):
            if node.tag in {qn(NS_W, "headerReference"), qn(NS_W, "titlePg")}:
                sect.remove(node)

        ref_even = ET.Element(qn(NS_W, "headerReference"))
        ref_even.set(qn(NS_W, "type"), "even")
        ref_even.set(qn(NS_R, "id"), header_blank)

        ref_default = ET.Element(qn(NS_W, "headerReference"))
        ref_default.set(qn(NS_W, "type"), "default")
        ref_default.set(qn(NS_R, "id"), header_blank)

        ref_first = ET.Element(qn(NS_W, "headerReference"))
        ref_first.set(qn(NS_W, "type"), "first")
        ref_first.set(qn(NS_R, "id"), header_first)

        sect.insert(0, ref_first)
        sect.insert(0, ref_default)
        sect.insert(0, ref_even)

        xml_bytes = ET.tostring(doc, encoding="utf-8", xml_declaration=True)

        with ZipFile(temp, "w") as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename == "word/document.xml":
                    data = xml_bytes
                zout.writestr(item, data)

    shutil.move(temp, THESIS)
    print(f"UPDATED={THESIS}")


if __name__ == "__main__":
    main()
