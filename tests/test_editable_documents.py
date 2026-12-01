from zipfile import ZipFile

from printstudio.editable_documents import read_document


def test_docx_import_preserves_structure_and_format(tmp_path):
    source = tmp_path / "文档.docx"
    with ZipFile(source, "w") as archive:
        archive.writestr(
            "word/document.xml",
            """<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
            <w:body>
              <w:p><w:pPr><w:pStyle w:val="Heading1"/><w:jc w:val="center"/></w:pPr>
                <w:r><w:rPr><w:rFonts w:ascii="Example Serif"/><w:sz w:val="36"/>
                  <w:b/><w:color w:val="224466"/></w:rPr><w:t>排版 &amp; Print</w:t></w:r>
              </w:p>
              <w:tbl><w:tr><w:tc><w:p><w:r><w:t>Cell contents</w:t></w:r></w:p>
              </w:tc></w:tr></w:tbl>
              <w:sectPr><w:pgSz w:w="14400" w:h="17280"/>
                <w:pgMar w:left="720" w:top="1440" w:right="720" w:bottom="1440"/>
              </w:sectPr>
            </w:body></w:document>""",
        )
    original = source.read_bytes()

    document = read_document(source)

    assert document.page_size == (254, 304.8)
    assert document.margins == (12.7, 25.4, 12.7, 25.4)
    assert document.blocks[0].startswith('<h1 style="text-align:center">')
    assert "font-family:Example Serif" in document.blocks[0]
    assert "font-size:18pt" in document.blocks[0]
    assert "font-weight:bold" in document.blocks[0]
    assert "color:#224466" in document.blocks[0]
    assert "排版 &amp; Print" in document.blocks[0]
    assert "<td>" in document.blocks[1]
    assert "Cell contents" in document.blocks[1]
    assert source.read_bytes() == original


def test_txt_import_preserves_unicode_and_blank_lines(tmp_path):
    source = tmp_path / "notes.txt"
    source.write_text("中文 & <literal>\n\nLast line", encoding="utf-8-sig")

    document = read_document(source)

    assert document.blocks == [
        "<p>中文 &amp; &lt;literal&gt;</p>",
        "<p><br></p>",
        "<p>Last line</p>",
    ]


def test_docx_inherits_paragraph_and_character_styles(tmp_path):
    source = tmp_path / "styles.docx"
    ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    with ZipFile(source, "w") as archive:
        archive.writestr(
            "word/document.xml",
            f"""<w:document xmlns:w="{ns}"><w:body><w:p>
              <w:pPr><w:pStyle w:val="Derived"/></w:pPr>
              <w:r><w:rPr><w:rStyle w:val="Emphasis"/><w:b w:val="0"/></w:rPr>
                <w:t>Styled content</w:t></w:r>
            </w:p></w:body></w:document>""",
        )
        archive.writestr(
            "word/styles.xml",
            f"""<w:styles xmlns:w="{ns}">
              <w:style w:type="paragraph" w:styleId="Base"><w:pPr><w:jc w:val="right"/></w:pPr>
                <w:rPr><w:rFonts w:ascii="Base Serif"/><w:b/></w:rPr></w:style>
              <w:style w:type="paragraph" w:styleId="Derived"><w:basedOn w:val="Base"/>
                <w:rPr><w:sz w:val="32"/></w:rPr></w:style>
              <w:style w:type="character" w:styleId="Emphasis"><w:rPr><w:i/></w:rPr></w:style>
            </w:styles>""",
        )

    result = read_document(source).blocks[0]

    assert "text-align:right" in result
    assert "font-family:Base Serif" in result
    assert "font-size:16pt" in result
    assert "font-style:italic" in result
    assert "font-weight:bold" not in result
