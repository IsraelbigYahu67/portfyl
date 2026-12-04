import xml.etree.ElementTree as ET

import pytest

from safe_xml import UnsafeXmlError, parse_untrusted_xml

BILLION_LAUGHS = (
    '<?xml version="1.0"?><!DOCTYPE lolz [<!ENTITY lol "lol">'
    '<!ENTITY lol2 "&lol;&lol;&lol;&lol;">]><r>&lol2;</r>'
)


def test_parses_plain_xml():
    root = parse_untrusted_xml('<FlexQueryResponse><a x="1"/></FlexQueryResponse>')
    assert root.find("a").get("x") == "1"


@pytest.mark.parametrize("text", [
    BILLION_LAUGHS,
    "<!doctype r><r/>",
    "﻿  <!DOCTYPE r><r/>",
    '<r><!ENTITY x "y"></r>',
])
def test_refuses_doctype_in_any_case_and_position(text):
    with pytest.raises(UnsafeXmlError):
        parse_untrusted_xml(text)


def test_unsafe_error_is_a_parse_error_for_existing_handlers():
    assert issubclass(UnsafeXmlError, ET.ParseError)


def test_malformed_xml_still_raises_parse_error():
    with pytest.raises(ET.ParseError):
        parse_untrusted_xml("<r>")
