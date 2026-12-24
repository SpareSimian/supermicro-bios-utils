# -*- coding: utf-8 -*-
import csv
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

PATH_SEP = " > "
ORDER_SUFFIX_RE = re.compile(r"^(.*?)\s*\[order=([^\]]+)\]$")

def parse_segment(segment: str) -> tuple[str, str]:
    match = ORDER_SUFFIX_RE.match(segment.strip())
    if match:
        return match.group(1).strip(), match.group(2).strip()
    return segment.strip(), ""

def parse_extra_attrs(attr_str: str) -> dict[str, str]:
    attrs = {}
    if not attr_str:
        return attrs
    for item in attr_str.split(";"):
        item = item.strip()
        if "=" in item:
            k, v = item.split("=", 1)
            attrs[k.strip()] = v.strip()
    return attrs

def determine_value_attr(attrs: dict[str, str], current_val: str, has_options: bool) -> str:
    setting_type = attrs.get("type", "").lower()
    if setting_type == "option" or has_options:
        return "selectedOption"
    if setting_type == "checkbox" or current_val in {"Checked", "Unchecked"}:
        return "checkedStatus"
    return "value"

def build_sum_xml(csv_path: Path, modified_only: bool = True) -> ET.ElementTree:
    root = ET.Element("BiosCfg")
    menu_cache: dict[tuple[tuple[str, str], ...], ET.Element] = {}

    def get_or_create_menu(menu_segments: list[str]) -> ET.Element:
        parent = root
        current_key: list[tuple[str, str]] = []
        for seg in menu_segments:
            menu_name, menu_order = parse_segment(seg)
            node_key = (menu_name, menu_order)
            current_key.append(node_key)
            key_tuple = tuple(current_key)
            if key_tuple not in menu_cache:
                menu_attrs = {"name": menu_name}
                if menu_order:
                    menu_attrs["order"] = menu_order
                menu_cache[key_tuple] = ET.SubElement(parent, "Menu", menu_attrs)
            parent = menu_cache[key_tuple]
        return parent

    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if modified_only and row.get("Status", "").strip() != "Modified":
                continue

            path_parts = [p.strip() for p in row["Path"].split(PATH_SEP)]
            menu_parts = path_parts[:-1]
            leaf_name, leaf_order = parse_segment(path_parts[-1])

            setting_name = row.get("Setting", "").strip() or leaf_name
            current_val = row.get("CurrentValue", "").strip()
            has_options = bool(row.get("Options", "").strip())

            extra_attrs = parse_extra_attrs(row.get("Attributes", ""))
            if leaf_order and "order" not in extra_attrs:
                extra_attrs["order"] = leaf_order

            val_attr = determine_value_attr(extra_attrs, current_val, has_options)

            setting_attrs = {"name": setting_name}
            setting_attrs.update(extra_attrs)
            setting_attrs[val_attr] = current_val

            parent_menu = get_or_create_menu(menu_parts)
            ET.SubElement(parent_menu, "Setting", setting_attrs)

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    return tree

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python csv2sum.py <input.csv> [output.xml] [--all]")
        sys.exit(1)

    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    include_all = "--all" in sys.argv

    in_csv = Path(args[0])
    out_xml = Path(args[1]) if len(args) > 1 else in_csv.with_suffix(".patch.xml")

    xml_tree = build_sum_xml(in_csv, modified_only=not include_all)
    xml_tree.write(out_xml, encoding="utf-8", xml_declaration=True)
    print(f"Wrote SUM XML patch to {out_xml}")
