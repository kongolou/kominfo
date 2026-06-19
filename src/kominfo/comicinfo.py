import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import List, Optional

import aiofiles


class YesNo(str, Enum):
    UNKNOWN = "Unknown"
    NO = "No"
    YES = "Yes"


class Manga(str, Enum):
    UNKNOWN = "Unknown"
    NO = "No"
    YES = "Yes"
    YES_AND_RIGHT_TO_LEFT = "YesAndRightToLeft"


class AgeRating(str, Enum):
    UNKNOWN = "Unknown"
    ADULTS_ONLY_18 = "Adults Only 18+"
    EARLY_CHILDHOOD = "Early Childhood"
    EVERYONE = "Everyone"
    EVERYONE_10 = "Everyone 10+"
    G = "G"
    KIDS_TO_ADULTS = "Kids to Adults"
    M = "M"
    MA15 = "MA15+"
    MATURE_17 = "Mature 17+"
    PG = "PG"
    R18 = "R18+"
    RATING_PENDING = "Rating Pending"
    TEEN = "Teen"
    X18 = "X18+"


class ComicPageType(str, Enum):
    FRONT_COVER = "FrontCover"
    INNER_COVER = "InnerCover"
    ROUNDUP = "Roundup"
    STORY = "Story"
    ADVERTISEMENT = "Advertisement"
    EDITORIAL = "Editorial"
    LETTERS = "Letters"
    PREVIEW = "Preview"
    BACK_COVER = "BackCover"
    OTHER = "Other"
    DELETED = "Deleted"


@dataclass
class ComicPageInfo:
    image: int  # required
    type: ComicPageType = ComicPageType.STORY
    double_page: bool = False
    image_size: int = 0
    key: str = ""
    bookmark: str = ""
    image_width: int = -1
    image_height: int = -1


@dataclass
class ArrayOfComicPageInfo:
    page: List[ComicPageInfo] = field(default_factory=list)


@dataclass
class ComicInfo:
    title: str = ""
    series: str = ""
    number: str = ""
    count: int = -1
    volume: int = -1
    alternate_series: str = ""
    alternate_number: str = ""
    alternate_count: int = -1
    summary: str = ""
    notes: str = ""
    year: int = -1
    month: int = -1
    day: int = -1
    writer: str = ""
    penciller: str = ""
    inker: str = ""
    colorist: str = ""
    letterer: str = ""
    cover_artist: str = ""
    editor: str = ""
    translator: str = ""
    publisher: str = ""
    imprint: str = ""
    genre: str = ""
    tags: str = ""
    web: str = ""
    page_count: int = 0
    language_iso: str = ""
    format: str = ""
    black_and_white: YesNo = YesNo.UNKNOWN
    manga: Manga = Manga.UNKNOWN
    characters: str = ""
    teams: str = ""
    locations: str = ""
    scan_information: str = ""
    story_arc: str = ""
    story_arc_number: str = ""
    series_group: str = ""
    age_rating: AgeRating = AgeRating.UNKNOWN
    pages: Optional[ArrayOfComicPageInfo] = None
    community_rating: Optional[float] = None  # Rating: 0-5, 0.1 increments
    main_character_or_team: str = ""
    review: str = ""
    gtin: str = ""


async def read_comic_info(path: Path) -> ComicInfo:
    """
    异步读取 ComicInfo.xml 文件并返回 ComicInfo 对象

    Args:
        path: ComicInfo.xml 文件路径

    Returns:
        ComicInfo: 解析后的漫画信息对象
    """
    async with aiofiles.open(path, "r", encoding="utf-8") as f:
        content = await f.read()

    root = ET.fromstring(content)
    return _parse_comic_info(root)


async def write_comic_info(path: Path, comic_info: ComicInfo) -> None:
    """
    异步将 ComicInfo 对象写入 XML 文件

    Args:
        path: 输出文件路径
        comic_info: 要写入的 ComicInfo 对象
    """
    root = _build_xml_element(comic_info)
    tree = ET.ElementTree(root)

    # 格式化 XML
    ET.indent(tree, space="  ")

    # 写入文件
    async with aiofiles.open(path, "w", encoding="utf-8") as f:
        xml_str = ET.tostring(root, encoding="unicode")
        await f.write('<?xml version="1.0" encoding="utf-8"?>\n')
        await f.write(xml_str)


def _parse_comic_info(root: ET.Element) -> ComicInfo:
    """解析 XML 元素为 ComicInfo 对象"""

    def get_text(tag: str, default: str = "") -> str:
        elem = root.find(tag)
        return elem.text if elem is not None and elem.text is not None else default

    def get_int(tag: str, default: int = -1) -> int:
        elem = root.find(tag)
        if elem is not None and elem.text is not None:
            try:
                return int(elem.text)
            except ValueError:
                return default
        return default

    def get_enum(tag: str, enum_class, default):
        elem = root.find(tag)
        if elem is not None and elem.text is not None:
            try:
                return enum_class(elem.text)
            except ValueError:
                return default
        return default

    def get_rating(tag: str) -> Optional[float]:
        elem = root.find(tag)
        if elem is not None and elem.text is not None:
            try:
                return float(elem.text)
            except ValueError:
                return None
        return None

    # 解析 Pages
    pages_elem = root.find("Pages")
    pages_info = None
    if pages_elem is not None:
        page_list = []
        for page_elem in pages_elem.findall("Page"):
            page_info = _parse_page_info(page_elem)
            if page_info:
                page_list.append(page_info)
        if page_list:
            pages_info = ArrayOfComicPageInfo(page=page_list)

    return ComicInfo(
        title=get_text("Title"),
        series=get_text("Series"),
        number=get_text("Number"),
        count=get_int("Count"),
        volume=get_int("Volume"),
        alternate_series=get_text("AlternateSeries"),
        alternate_number=get_text("AlternateNumber"),
        alternate_count=get_int("AlternateCount"),
        summary=get_text("Summary"),
        notes=get_text("Notes"),
        year=get_int("Year"),
        month=get_int("Month"),
        day=get_int("Day"),
        writer=get_text("Writer"),
        penciller=get_text("Penciller"),
        inker=get_text("Inker"),
        colorist=get_text("Colorist"),
        letterer=get_text("Letterer"),
        cover_artist=get_text("CoverArtist"),
        editor=get_text("Editor"),
        translator=get_text("Translator"),
        publisher=get_text("Publisher"),
        imprint=get_text("Imprint"),
        genre=get_text("Genre"),
        tags=get_text("Tags"),
        web=get_text("Web"),
        page_count=get_int("PageCount", default=0),
        language_iso=get_text("LanguageISO"),
        format=get_text("Format"),
        black_and_white=get_enum("BlackAndWhite", YesNo, YesNo.UNKNOWN),
        manga=get_enum("Manga", Manga, Manga.UNKNOWN),
        characters=get_text("Characters"),
        teams=get_text("Teams"),
        locations=get_text("Locations"),
        scan_information=get_text("ScanInformation"),
        story_arc=get_text("StoryArc"),
        story_arc_number=get_text("StoryArcNumber"),
        series_group=get_text("SeriesGroup"),
        age_rating=get_enum("AgeRating", AgeRating, AgeRating.UNKNOWN),
        pages=pages_info,
        community_rating=get_rating("CommunityRating"),
        main_character_or_team=get_text("MainCharacterOrTeam"),
        review=get_text("Review"),
        gtin=get_text("GTIN"),
    )


def _parse_page_info(elem: ET.Element) -> Optional[ComicPageInfo]:
    """解析 Page 元素为 ComicPageInfo 对象"""
    try:
        image = int(elem.get("Image", "0"))
    except ValueError:
        return None

    page_type_str = elem.get("Type", "Story")
    try:
        page_type = ComicPageType(page_type_str)
    except ValueError:
        page_type = ComicPageType.STORY

    double_page = elem.get("DoublePage", "false").lower() == "true"

    try:
        image_size = int(elem.get("ImageSize", "0"))
    except ValueError:
        image_size = 0

    try:
        image_width = int(elem.get("ImageWidth", "-1"))
    except ValueError:
        image_width = -1

    try:
        image_height = int(elem.get("ImageHeight", "-1"))
    except ValueError:
        image_height = -1

    return ComicPageInfo(
        image=image,
        type=page_type,
        double_page=double_page,
        image_size=image_size,
        key=elem.get("Key", ""),
        bookmark=elem.get("Bookmark", ""),
        image_width=image_width,
        image_height=image_height,
    )


def _build_xml_element(comic_info: ComicInfo) -> ET.Element:
    """构建 XML 根元素"""
    root = ET.Element("ComicInfo")

    # 简单文本字段
    text_fields = [
        ("Title", comic_info.title),
        ("Series", comic_info.series),
        ("Number", comic_info.number),
        ("AlternateSeries", comic_info.alternate_series),
        ("AlternateNumber", comic_info.alternate_number),
        ("Summary", comic_info.summary),
        ("Notes", comic_info.notes),
        ("Writer", comic_info.writer),
        ("Penciller", comic_info.penciller),
        ("Inker", comic_info.inker),
        ("Colorist", comic_info.colorist),
        ("Letterer", comic_info.letterer),
        ("CoverArtist", comic_info.cover_artist),
        ("Editor", comic_info.editor),
        ("Translator", comic_info.translator),
        ("Publisher", comic_info.publisher),
        ("Imprint", comic_info.imprint),
        ("Genre", comic_info.genre),
        ("Tags", comic_info.tags),
        ("Web", comic_info.web),
        ("LanguageISO", comic_info.language_iso),
        ("Format", comic_info.format),
        ("Characters", comic_info.characters),
        ("Teams", comic_info.teams),
        ("Locations", comic_info.locations),
        ("ScanInformation", comic_info.scan_information),
        ("StoryArc", comic_info.story_arc),
        ("StoryArcNumber", comic_info.story_arc_number),
        ("SeriesGroup", comic_info.series_group),
        ("MainCharacterOrTeam", comic_info.main_character_or_team),
        ("Review", comic_info.review),
        ("GTIN", comic_info.gtin),
    ]
    for tag, value in text_fields:
        if value:
            elem = ET.SubElement(root, tag)
            elem.text = value

    # 整数字段（跳过 -1 默认值）
    int_fields = [
        ("Count", comic_info.count, -1),
        ("Volume", comic_info.volume, -1),
        ("AlternateCount", comic_info.alternate_count, -1),
        ("Year", comic_info.year, -1),
        ("Month", comic_info.month, -1),
        ("Day", comic_info.day, -1),
        ("PageCount", comic_info.page_count, 0),
    ]
    for tag, value, default in int_fields:
        if value != default:
            elem = ET.SubElement(root, tag)
            elem.text = str(value)

    # 枚举字段（跳过 Unknown）
    if comic_info.black_and_white != YesNo.UNKNOWN:
        elem = ET.SubElement(root, "BlackAndWhite")
        elem.text = comic_info.black_and_white.value

    if comic_info.manga != Manga.UNKNOWN:
        elem = ET.SubElement(root, "Manga")
        elem.text = comic_info.manga.value

    if comic_info.age_rating != AgeRating.UNKNOWN:
        elem = ET.SubElement(root, "AgeRating")
        elem.text = comic_info.age_rating.value

    # Rating 字段
    if comic_info.community_rating is not None:
        elem = ET.SubElement(root, "CommunityRating")
        elem.text = f"{comic_info.community_rating:.1f}"

    # Pages 字段
    if comic_info.pages and comic_info.pages.page:
        pages_elem = ET.SubElement(root, "Pages")
        for page_info in comic_info.pages.page:
            page_elem = ET.SubElement(pages_elem, "Page")
            page_elem.set("Image", str(page_info.image))
            if page_info.type != ComicPageType.STORY:
                page_elem.set("Type", page_info.type.value)
            if page_info.double_page:
                page_elem.set("DoublePage", "true")
            if page_info.image_size != 0:
                page_elem.set("ImageSize", str(page_info.image_size))
            if page_info.key:
                page_elem.set("Key", page_info.key)
            if page_info.bookmark:
                page_elem.set("Bookmark", page_info.bookmark)
            if page_info.image_width != -1:
                page_elem.set("ImageWidth", str(page_info.image_width))
            if page_info.image_height != -1:
                page_elem.set("ImageHeight", str(page_info.image_height))

    return root
