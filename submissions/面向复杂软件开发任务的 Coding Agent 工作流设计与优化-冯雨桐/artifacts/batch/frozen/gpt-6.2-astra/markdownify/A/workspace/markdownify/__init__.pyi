from typing import Any, Callable, Optional, Set, Tuple, Union
from bs4 import BeautifulSoup, NavigableString, Tag

ATX: str
ATX_CLOSED: str
UNDERLINED: str
SETEXT: str
SPACES: str
BACKSLASH: str
ASTERISK: str
UNDERSCORE: str
LSTRIP: str
RSTRIP: str
STRIP: str
STRIP_ONE: str
__version__: str

_Context = Set[str]
_Handler = Callable[[Tag, str, _Context], str]
_Node = Union[Tag, NavigableString]

def markdownify(html: Union[str, bytes], **options: Any) -> str: ...
def chomp(text: str) -> Tuple[str, str, str]: ...
def strip_pre(text: str) -> str: ...
def strip1_pre(text: str) -> str: ...
def _todict(obj: object) -> dict[str, Any]: ...
def abstract_inline_conversion(markup_fn: Callable[[MarkdownConverter], str]) -> Callable[[MarkdownConverter, Tag, str, _Context], str]: ...
def should_remove_whitespace_inside(el: Optional[_Node]) -> bool: ...
def should_remove_whitespace_outside(el: Optional[_Node]) -> bool: ...
def _is_block_content_element(el: Optional[_Node]) -> bool: ...
def _prev_block_content_sibling(el: _Node) -> Optional[_Node]: ...
def _next_block_content_sibling(el: _Node) -> Optional[_Node]: ...

class MarkdownConverter:
    class DefaultOptions:
        strip: Optional[list[str]]
        convert: Optional[list[str]]
        heading_style: str
        autolinks: bool
        default_title: bool
        bullets: Union[str, list[str]]
        strong_em_symbol: str
        sub_symbol: str
        sup_symbol: str
        newline_style: str
        code_language: str
        code_language_callback: Optional[Callable[[Tag], Optional[str]]]
        escape_asterisks: bool
        escape_underscores: bool
        escape_misc: bool
        table_infer_header: bool
        keep_inline_images_in: list[str]
        wrap: bool
        wrap_width: int
        strip_document: Optional[str]
        strip_pre: Optional[str]
        bs4_options: Union[str, dict[str, Any]]
    class Options: ...
    options: dict[str, Any]
    convert_fn_cache: dict[str, Optional[_Handler]]
    def __init__(self, **options: Any) -> None: ...
    def parse(self, html: Union[str, bytes]) -> BeautifulSoup: ...
    def convert(self, html: Union[str, bytes]) -> str: ...
    def convert_soup(self, soup: Tag) -> str: ...
    def process_element(self, node: _Node, parent_tags: Optional[_Context] = ...) -> str: ...
    def process_text(self, el: NavigableString, parent_tags: Optional[_Context] = ...) -> str: ...
    def process_tag(self, node: Tag, parent_tags: Optional[_Context] = ...) -> str: ...
    def should_convert_tag(self, tag: str) -> bool: ...
    def get_conv_fn(self, tag_name: str) -> Optional[_Handler]: ...
    def get_conv_fn_cached(self, tag_name: str) -> Optional[_Handler]: ...
    def escape(self, text: str, parent_tags: Optional[_Context] = ...) -> str: ...
    def underline(self, text: str, pad_char: str) -> str: ...
    def convert_hN(self, n: int, el: Tag, text: str, parent_tags: _Context) -> str: ...
    def convert_div(self, el: Tag, text: str, parent_tags: _Context) -> str: ...
    convert__document_ = convert_div
    convert_a = convert_div
    convert_article = convert_div
    convert_aside = convert_div
    convert_b = convert_div
    convert_blockquote = convert_div
    convert_br = convert_div
    convert_caption = convert_div
    convert_code = convert_div
    convert_dd = convert_div
    convert_del = convert_div
    convert_dl = convert_div
    convert_dt = convert_div
    convert_em = convert_div
    convert_figcaption = convert_div
    convert_figure = convert_div
    convert_footer = convert_div
    convert_header = convert_div
    convert_hr = convert_div
    convert_i = convert_div
    convert_img = convert_div
    convert_kbd = convert_div
    convert_li = convert_div
    convert_list = convert_div
    convert_main = convert_div
    convert_ol = convert_div
    convert_p = convert_div
    convert_pre = convert_div
    convert_q = convert_div
    convert_s = convert_div
    convert_samp = convert_div
    convert_script = convert_div
    convert_section = convert_div
    convert_strike = convert_div
    convert_strong = convert_div
    convert_style = convert_div
    convert_sub = convert_div
    convert_sup = convert_div
    convert_table = convert_div
    convert_td = convert_div
    convert_th = convert_div
    convert_tr = convert_div
    convert_ul = convert_div
    convert_video = convert_div
