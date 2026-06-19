import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from kominfo import (
    AgeRating,
    ArrayOfComicPageInfo,
    ComicInfo,
    ComicPageInfo,
    ComicPageType,
    Manga,
    YesNo,
    read_comic_info,
    write_comic_info,
)

# ---- read_comic_info --------------------------------------------------------


@pytest.mark.asyncio
async def test_read_empty_root():
    """读取只有根元素的 XML，应返回所有字段为默认值的 ComicInfo."""
    xml = "<ComicInfo />"
    path = _temp_xml(xml)
    result = await read_comic_info(path)
    assert result == ComicInfo()


@pytest.mark.asyncio
async def test_read_text_fields():
    """读取含有文本字段的 XML."""
    xml = """<ComicInfo>
  <Title>My Comic</Title>
  <Series>My Series</Series>
  <Number>001</Number>
  <Summary>A great story</Summary>
  <Writer>John Doe</Writer>
  <Publisher>ACME</Publisher>
</ComicInfo>"""
    result = await read_comic_info(_temp_xml(xml))
    assert result.title == "My Comic"
    assert result.series == "My Series"
    assert result.number == "001"
    assert result.summary == "A great story"
    assert result.writer == "John Doe"
    assert result.publisher == "ACME"


@pytest.mark.asyncio
async def test_read_int_fields():
    """读取含有整数字段的 XML."""
    xml = """<ComicInfo>
  <Count>42</Count>
  <Volume>3</Volume>
  <Year>2024</Year>
  <Month>6</Month>
  <Day>15</Day>
  <PageCount>200</PageCount>
  <AlternateCount>0</AlternateCount>
</ComicInfo>"""
    result = await read_comic_info(_temp_xml(xml))
    assert result.count == 42
    assert result.volume == 3
    assert result.year == 2024
    assert result.month == 6
    assert result.day == 15
    assert result.page_count == 200
    assert result.alternate_count == 0


@pytest.mark.asyncio
async def test_read_invalid_int_falls_back_to_default():
    """读取整数字段为无效值时，应回退到默认值 -1."""
    xml = """<ComicInfo>
  <Count>not-a-number</Count>
  <Volume></Volume>
  <Year>-999</Year>
</ComicInfo>"""
    result = await read_comic_info(_temp_xml(xml))
    assert result.count == -1
    assert result.volume == -1
    assert result.year == -999  # "-999" 是合法的 int


@pytest.mark.asyncio
async def test_read_enum_fields():
    """读取枚举字段."""
    xml = """<ComicInfo>
  <BlackAndWhite>Yes</BlackAndWhite>
  <Manga>No</Manga>
  <AgeRating>Everyone</AgeRating>
</ComicInfo>"""
    result = await read_comic_info(_temp_xml(xml))
    assert result.black_and_white == YesNo.YES
    assert result.manga == Manga.NO
    assert result.age_rating == AgeRating.EVERYONE


@pytest.mark.asyncio
async def test_read_invalid_enum_falls_back_to_unknown():
    """读取无效的枚举值应回退到 UNKNOWN."""
    xml = """<ComicInfo>
  <BlackAndWhite>InvalidValue</BlackAndWhite>
</ComicInfo>"""
    result = await read_comic_info(_temp_xml(xml))
    assert result.black_and_white == YesNo.UNKNOWN


@pytest.mark.asyncio
async def test_read_community_rating():
    """读取 CommunityRating 浮点字段."""
    xml = """<ComicInfo>
  <CommunityRating>4.5</CommunityRating>
</ComicInfo>"""
    result = await read_comic_info(_temp_xml(xml))
    assert result.community_rating == pytest.approx(4.5)


@pytest.mark.asyncio
async def test_read_community_rating_invalid():
    """读取无效的 CommunityRating 应回退到 None."""
    xml = """<ComicInfo>
  <CommunityRating>not-a-number</CommunityRating>
</ComicInfo>"""
    result = await read_comic_info(_temp_xml(xml))
    assert result.community_rating is None


@pytest.mark.asyncio
async def test_read_pages():
    """读取包含 Pages/Page 元素的 XML."""
    xml = """<ComicInfo>
  <Pages>
    <Page Image="0" Type="FrontCover" DoublePage="true" ImageSize="12345"
          Key="cover" Bookmark="start" ImageWidth="800" ImageHeight="1200" />
    <Page Image="1" />
    <Page Image="2" Type="BackCover" ImageWidth="800" ImageHeight="1200" />
  </Pages>
</ComicInfo>"""
    result = await read_comic_info(_temp_xml(xml))
    assert result.pages is not None
    assert len(result.pages.page) == 3

    p0 = result.pages.page[0]
    assert p0.image == 0
    assert p0.type == ComicPageType.FRONT_COVER
    assert p0.double_page is True
    assert p0.image_size == 12345
    assert p0.key == "cover"
    assert p0.bookmark == "start"
    assert p0.image_width == 800
    assert p0.image_height == 1200

    p1 = result.pages.page[1]
    assert p1.image == 1
    assert p1.type == ComicPageType.STORY  # default
    assert p1.double_page is False

    p2 = result.pages.page[2]
    assert p2.image == 2
    assert p2.type == ComicPageType.BACK_COVER


@pytest.mark.asyncio
async def test_read_page_with_invalid_image_skipped():
    """Pages 中 Image 属性无效时跳过该 Page."""
    xml = """<ComicInfo>
  <Pages>
    <Page Image="0" />
    <Page Image="invalid" />
    <Page Image="2" />
  </Pages>
</ComicInfo>"""
    result = await read_comic_info(_temp_xml(xml))
    assert result.pages is not None
    assert len(result.pages.page) == 2
    assert result.pages.page[0].image == 0
    assert result.pages.page[1].image == 2


@pytest.mark.asyncio
async def test_read_page_invalid_type_falls_back_to_story():
    """Page 的 Type 无效时回退到 STORY."""
    xml = """<ComicInfo>
  <Pages>
    <Page Image="0" Type="NotARealType" />
  </Pages>
</ComicInfo>"""
    result = await read_comic_info(_temp_xml(xml))
    assert result.pages is not None
    assert result.pages.page[0].type == ComicPageType.STORY


@pytest.mark.asyncio
async def test_read_all_fields():
    """读取包含所有主要字段的完整 XML 进行综合验证."""
    xml = """<ComicInfo>
  <Title>Batman</Title>
  <Series>Batman (2016)</Series>
  <Number>150</Number>
  <Count>150</Count>
  <Volume>3</Volume>
  <AlternateSeries>Detective Comics</AlternateSeries>
  <AlternateNumber>1027</AlternateNumber>
  <AlternateCount>0</AlternateCount>
  <Summary>The Dark Knight returns</Summary>
  <Notes>Variant Cover</Notes>
  <Year>2024</Year>
  <Month>7</Month>
  <Day>2</Day>
  <Writer>Chip Zdarsky</Writer>
  <Penciller>Jorge Jimenez</Penciller>
  <Inker>Jorge Jimenez</Inker>
  <Colorist>Tomeu Morey</Colorist>
  <Letterer>Clayton Cowles</Letterer>
  <CoverArtist>Jorge Jimenez</CoverArtist>
  <Editor>Ben Abernathy</Editor>
  <Publisher>DC Comics</Publisher>
  <Genre>Superhero</Genre>
  <LanguageISO>en</LanguageISO>
  <Format>Comic</Format>
  <BlackAndWhite>No</BlackAndWhite>
  <Manga>No</Manga>
  <AgeRating>Teen</AgeRating>
  <CommunityRating>4.2</CommunityRating>
  <Characters>Batman, Robin, Joker</Characters>
  <Teams>Bat Family</Teams>
  <Locations>Gotham City</Locations>
  <ScanInformation>Digital</ScanInformation>
  <StoryArc>Dark City</StoryArc>
  <StoryArcNumber>1</StoryArcNumber>
  <SeriesGroup>Batman</SeriesGroup>
  <MainCharacterOrTeam>Batman</MainCharacterOrTeam>
  <Review>Excellent issue</Review>
</ComicInfo>"""
    result = await read_comic_info(_temp_xml(xml))
    assert result.title == "Batman"
    assert result.series == "Batman (2016)"
    assert result.number == "150"
    assert result.count == 150
    assert result.volume == 3
    assert result.year == 2024
    assert result.month == 7
    assert result.day == 2
    assert result.writer == "Chip Zdarsky"
    assert result.penciller == "Jorge Jimenez"
    assert result.publisher == "DC Comics"
    assert result.genre == "Superhero"
    assert result.black_and_white == YesNo.NO
    assert result.manga == Manga.NO
    assert result.age_rating == AgeRating.TEEN
    assert result.community_rating == pytest.approx(4.2)
    assert result.characters == "Batman, Robin, Joker"
    assert result.teams == "Bat Family"
    assert result.locations == "Gotham City"
    assert result.story_arc == "Dark City"
    assert result.story_arc_number == "1"
    assert result.series_group == "Batman"
    assert result.main_character_or_team == "Batman"
    assert result.review == "Excellent issue"

    # 未设置的字段应为默认值
    assert result.translator == ""
    assert result.imprint == ""
    assert result.web == ""
    assert result.tags == ""
    assert result.page_count == 0
    assert result.pages is None


# ---- write_comic_info -------------------------------------------------------


@pytest.mark.asyncio
async def test_write_default_comic_info():
    """写入默认 ComicInfo 对象应只产生根元素."""
    path = _temp_path()
    await write_comic_info(path, ComicInfo())
    content = path.read_text(encoding="utf-8")
    assert '<?xml version="1.0" encoding="utf-8"?>' in content
    root = ET.fromstring(content.split("\n", 1)[1])
    assert root.tag == "ComicInfo"
    assert len(root) == 0  # 默认值都被过滤掉


@pytest.mark.asyncio
async def test_write_text_fields():
    """写入文本字段到 XML."""
    ci = ComicInfo(title="Test", series="Test Series", writer="Tester")
    result = await _write_and_parse(ci)
    assert _text(result, "Title") == "Test"
    assert _text(result, "Series") == "Test Series"
    assert _text(result, "Writer") == "Tester"
    # 未设置的文本字段不应出现
    assert result.find("Publisher") is None


@pytest.mark.asyncio
async def test_write_int_fields():
    """写入整数字段到 XML."""
    ci = ComicInfo(count=10, volume=2, year=2024, month=6, day=15)
    result = await _write_and_parse(ci)
    assert _text(result, "Count") == "10"
    assert _text(result, "Volume") == "2"
    assert _text(result, "Year") == "2024"
    assert _text(result, "Month") == "6"
    assert _text(result, "Day") == "15"


@pytest.mark.asyncio
async def test_write_int_defaults_omitted():
    """默认整数值 (-1) 不应写入 XML."""
    ci = ComicInfo(count=-1, volume=-1, year=2024)
    result = await _write_and_parse(ci)
    assert result.find("Count") is None
    assert result.find("Volume") is None
    assert _text(result, "Year") == "2024"


@pytest.mark.asyncio
async def test_write_page_count_default_omitted():
    """PageCount 为默认值 0 时不应写入 XML."""
    ci = ComicInfo(page_count=0)
    result = await _write_and_parse(ci)
    assert result.find("PageCount") is None

    ci.page_count = 200
    result = await _write_and_parse(ci)
    assert _text(result, "PageCount") == "200"


@pytest.mark.asyncio
async def test_write_enum_fields():
    """写入非 UNKNOWN 的枚举字段."""
    ci = ComicInfo(
        black_and_white=YesNo.YES,
        manga=Manga.NO,
        age_rating=AgeRating.TEEN,
    )
    result = await _write_and_parse(ci)
    assert _text(result, "BlackAndWhite") == "Yes"
    assert _text(result, "Manga") == "No"
    assert _text(result, "AgeRating") == "Teen"


@pytest.mark.asyncio
async def test_write_enum_unknown_omitted():
    """UNKNOWN 枚举值不应写入 XML."""
    ci = ComicInfo(
        black_and_white=YesNo.UNKNOWN,
        manga=Manga.UNKNOWN,
        age_rating=AgeRating.UNKNOWN,
    )
    result = await _write_and_parse(ci)
    assert result.find("BlackAndWhite") is None
    assert result.find("Manga") is None
    assert result.find("AgeRating") is None


@pytest.mark.asyncio
async def test_write_community_rating():
    """写入 CommunityRating 浮点字段."""
    ci = ComicInfo(community_rating=3.0)
    result = await _write_and_parse(ci)
    assert _text(result, "CommunityRating") == "3.0"

    ci.community_rating = 4.5
    result = await _write_and_parse(ci)
    assert _text(result, "CommunityRating") == "4.5"


@pytest.mark.asyncio
async def test_write_community_rating_none_omitted():
    """CommunityRating 为 None 时不应写入 XML."""
    ci = ComicInfo(community_rating=None)
    result = await _write_and_parse(ci)
    assert result.find("CommunityRating") is None


@pytest.mark.asyncio
async def test_write_pages():
    """写入包含 Pages 信息的 ComicInfo."""
    ci = ComicInfo(
        pages=ArrayOfComicPageInfo(
            page=[
                ComicPageInfo(image=0, type=ComicPageType.FRONT_COVER),
                ComicPageInfo(
                    image=1,
                    double_page=True,
                    image_size=12345,
                    key="chapter1",
                    bookmark="start",
                    image_width=800,
                    image_height=1200,
                ),
                ComicPageInfo(image=2, type=ComicPageType.BACK_COVER),
            ]
        )
    )
    result = await _write_and_parse(ci)
    pages_elem = result.find("Pages")
    assert pages_elem is not None
    page_elems = pages_elem.findall("Page")
    assert len(page_elems) == 3
    assert page_elems[0].get("Image") == "0"
    assert page_elems[0].get("Type") == "FrontCover"
    assert page_elems[1].get("Image") == "1"
    assert page_elems[1].get("DoublePage") == "true"
    assert page_elems[1].get("ImageSize") == "12345"
    assert page_elems[1].get("Key") == "chapter1"
    assert page_elems[1].get("Bookmark") == "start"
    assert page_elems[1].get("ImageWidth") == "800"
    assert page_elems[1].get("ImageHeight") == "1200"
    assert page_elems[2].get("Image") == "2"
    assert page_elems[2].get("Type") == "BackCover"


@pytest.mark.asyncio
async def test_write_pages_empty_list_omitted():
    """Pages 列表为空时不应写入 XML."""
    ci = ComicInfo(pages=ArrayOfComicPageInfo(page=[]))
    result = await _write_and_parse(ci)
    assert result.find("Pages") is None


@pytest.mark.asyncio
async def test_write_pages_none_omitted():
    """Pages 为 None 时不应写入 XML."""
    ci = ComicInfo(pages=None)
    result = await _write_and_parse(ci)
    assert result.find("Pages") is None


@pytest.mark.asyncio
async def test_write_page_defaults_omitted():
    """Page 元素中默认值属性应被省略."""
    ci = ComicInfo(
        pages=ArrayOfComicPageInfo(
            page=[
                ComicPageInfo(
                    image=0,
                    type=ComicPageType.STORY,  # default type
                    double_page=False,
                    image_size=0,
                    image_width=-1,
                    image_height=-1,
                )
            ]
        )
    )
    result = await _write_and_parse(ci)
    page_elem = result.find("Pages/Page")
    assert page_elem is not None
    assert page_elem.get("Image") == "0"
    # STORY 是默认 Type，不应出现
    assert page_elem.get("Type") is None
    # DoublePage 默认为 false，不应出现
    assert page_elem.get("DoublePage") is None
    assert page_elem.get("ImageSize") is None
    assert page_elem.get("ImageWidth") is None
    assert page_elem.get("ImageHeight") is None


@pytest.mark.asyncio
async def test_write_manga_yes_and_right_to_left():
    """验证 Manga.YesAndRightToLeft 枚举值正确序列化."""
    ci = ComicInfo(manga=Manga.YES_AND_RIGHT_TO_LEFT)
    result = await _write_and_parse(ci)
    assert _text(result, "Manga") == "YesAndRightToLeft"


# ---- round-trip ------------------------------------------------------------


@pytest.mark.asyncio
async def test_round_trip_default():
    """默认 ComicInfo 写入后再读取，结果应相同."""
    ci = ComicInfo()
    path = _temp_path()
    await write_comic_info(path, ci)
    result = await read_comic_info(path)
    assert result == ci


@pytest.mark.asyncio
async def test_round_trip_full():
    """完整 ComicInfo 写入后再读取，所有字段应一致."""
    ci = ComicInfo(
        title="Spider-Man",
        series="Amazing Spider-Man",
        number="1",
        count=900,
        volume=1,
        year=2024,
        month=6,
        day=19,
        writer="Stan Lee",
        penciller="Steve Ditko",
        publisher="Marvel",
        genre="Superhero",
        language_iso="en",
        format="Comic",
        black_and_white=YesNo.NO,
        manga=Manga.NO,
        age_rating=AgeRating.EVERYONE,
        community_rating=4.5,
        characters="Spider-Man, Green Goblin",
        teams="Avengers",
        locations="New York",
        story_arc="The Beginning",
        story_arc_number="1",
        series_group="Spider-Man",
        pages=ArrayOfComicPageInfo(
            page=[
                ComicPageInfo(image=0, type=ComicPageType.FRONT_COVER),
                ComicPageInfo(
                    image=1,
                    double_page=True,
                    key="splash",
                    bookmark="intro",
                    image_width=1920,
                    image_height=1080,
                ),
                ComicPageInfo(image=2, type=ComicPageType.BACK_COVER),
            ]
        ),
    )
    path = _temp_path()
    await write_comic_info(path, ci)
    result = await read_comic_info(path)

    assert result.title == ci.title
    assert result.series == ci.series
    assert result.number == ci.number
    assert result.count == ci.count
    assert result.volume == ci.volume
    assert result.year == ci.year
    assert result.month == ci.month
    assert result.day == ci.day
    assert result.writer == ci.writer
    assert result.penciller == ci.penciller
    assert result.publisher == ci.publisher
    assert result.genre == ci.genre
    assert result.language_iso == ci.language_iso
    assert result.format == ci.format
    assert result.black_and_white == ci.black_and_white
    assert result.manga == ci.manga
    assert result.age_rating == ci.age_rating
    assert result.community_rating == ci.community_rating
    assert result.characters == ci.characters
    assert result.teams == ci.teams
    assert result.locations == ci.locations
    assert result.story_arc == ci.story_arc
    assert result.story_arc_number == ci.story_arc_number
    assert result.series_group == ci.series_group

    assert result.pages is not None
    assert len(result.pages.page) == 3
    assert result.pages.page[0].image == 0
    assert result.pages.page[0].type == ComicPageType.FRONT_COVER
    assert result.pages.page[1].image == 1
    assert result.pages.page[1].double_page is True
    assert result.pages.page[1].key == "splash"
    assert result.pages.page[1].bookmark == "intro"
    assert result.pages.page[1].image_width == 1920
    assert result.pages.page[1].image_height == 1080
    assert result.pages.page[2].image == 2
    assert result.pages.page[2].type == ComicPageType.BACK_COVER


@pytest.mark.asyncio
async def test_round_trip_manga_enum():
    """验证 Manga.YesAndRightToLeft 的往返一致性."""
    ci = ComicInfo(manga=Manga.YES_AND_RIGHT_TO_LEFT)
    path = _temp_path()
    await write_comic_info(path, ci)
    result = await read_comic_info(path)
    assert result.manga == Manga.YES_AND_RIGHT_TO_LEFT


# ---- helpers ----------------------------------------------------------------


def _temp_xml(content: str) -> Path:
    """将 XML 字符串写入临时文件，返回 Path."""
    import tempfile

    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".xml", delete=False)
    tmp.write(content)
    tmp.close()
    return Path(tmp.name)


def _temp_path() -> Path:
    """创建临时文件路径."""
    import tempfile

    tmp = tempfile.NamedTemporaryFile(suffix=".xml", delete=False)
    tmp.close()
    return Path(tmp.name)


async def _write_and_parse(ci: ComicInfo) -> ET.Element:
    """写入 ComicInfo 到临时文件，再读取解析为 ElementTree."""
    path = _temp_path()
    await write_comic_info(path, ci)
    content = path.read_text(encoding="utf-8")
    _, xml_body = content.split("\n", 1)
    return ET.fromstring(xml_body)


def _text(root: ET.Element, tag: str) -> str | None:
    """辅助：获取子元素文本."""
    elem = root.find(tag)
    return elem.text if elem is not None else None
