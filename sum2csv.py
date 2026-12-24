# -*- coding: utf-8 -*-
import csv
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

PATH_SEP = " > "

def format_menu_segment(menu_elem: ET.Element) -> str:
    name = menu_elem.attrib.get("name", "Unnamed_Menu").strip()
    order = menu_elem.attrib.get("order", "").strip()
    return f"{name} [order={order}]" if order else name

def parse_sum_xml(xml_path: Path) -> list[dict]:
    # Read with fallback in case SUM outputs extended ASCII (®, µ) without a matching encoding header
    raw_bytes = xml_path.read_bytes()
    try:
        xml_text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        xml_text = raw_bytes.decode("cp1252")

    root = ET.fromstring(xml_text)

    # Strip default XML namespaces if present so tag names match cleanly
    for elem in root.iter():
        if "}" in elem.tag:
            elem.tag = elem.tag.split("}", 1)[1]

    rows = []

    def walk(node: ET.Element, menu_path: list[str]):
        for child in node:
            tag = child.tag

            if tag == "Menu":
                segment = format_menu_segment(child)
                walk(child, menu_path + [segment])

            elif tag == "Setting":
                setting_name = child.attrib.get("name", "Unnamed_Setting").strip()
                setting_order = child.attrib.get("order", "").strip()
                leaf_label = f"{setting_name} [order={setting_order}]" if setting_order else setting_name
                full_path = PATH_SEP.join(menu_path + [leaf_label])

                # 1. Extract current value across Option, CheckBox, and Numeric/String settings
                current_val = ""
                for attr in ("selectedOption", "checkedStatus", "value"):
                    if attr in child.attrib:
                        current_val = child.attrib[attr].strip()
                        break

                # 2. Extract default value and available options from <Information>
                default_val = ""
                options_list = []
                info_node = child.find("Information")
                search_root = info_node if info_node is not None else child

                for def_tag in ("DefaultOption", "DefaultStatus", "DefaultValue"):
                    def_node = search_root.find(def_tag)
                    if def_node is not None and def_node.text:
                        default_val = def_node.text.strip()
                        break

                avail_node = search_root.find("AvailableOptions")
                if avail_node is not None:
                    options_list = [
                        opt.text.strip()
                        for opt in avail_node.findall("Option")
                        if opt.text and opt.text.strip()
                    ]

                # 3. Capture remaining metadata attributes (including order and type)
                handled_keys = {"name", "selectedOption", "checkedStatus", "value"}
                extra_attrs = {
                    k: v
                    for k, v in child.attrib.items()
                    if k not in handled_keys
                }

                is_modified = bool(current_val) and bool(default_val) and (current_val != default_val)

                rows.append({
                    "Path": full_path,
                    "Setting": setting_name,
                    "CurrentValue": current_val,
                    "DefaultValue": default_val,
                    "Status": "Modified" if is_modified else "Unchanged",
                    "Options": " | ".join(options_list),
                    "Attributes": "; ".join(f"{k}={v}" for k, v in sorted(extra_attrs.items())),
                })
            else:
                walk(child, menu_path)

    walk(root, [])
    return rows

def write_csv(rows: list[dict], csv_path: Path):
    if not rows:
        print("No <Setting> elements found. Check the XML structure.", file=sys.stderr)
        return

    # Sort by Path so line-by-line diffs remain aligned even if XML node order shifts
    rows.sort(key=lambda r: r["Path"])

    fieldnames = ["Path", "Setting", "CurrentValue", "DefaultValue", "Status", "Options", "Attributes"]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python sum2csv.py <input.xml> [output.csv]")
        sys.exit(1)

    in_file = Path(sys.argv[1])
    out_file = Path(sys.argv[2]) if len(sys.argv) > 2 else in_file.with_suffix(".csv")

    parsed_rows = parse_sum_xml(in_file)
    write_csv(parsed_rows, out_file)
    print(f"Wrote {len(parsed_rows)} settings to {out_file}")
