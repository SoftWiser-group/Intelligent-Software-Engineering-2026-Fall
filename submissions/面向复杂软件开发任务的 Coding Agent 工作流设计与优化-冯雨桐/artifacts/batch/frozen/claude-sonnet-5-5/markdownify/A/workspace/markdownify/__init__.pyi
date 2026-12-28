from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Union

from bs4 import BeautifulSoup, Tag

__version__: str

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

def chomp(text: str) -> Tuple[str, str, str]: ...
def abstract_inline_conversion(
    markup_fn: Callable[[MarkdownConverter], str]
) -> Callable[[MarkdownConverter, Tag, str, Set[str]], str]: ...
def _todict(obj: Any) -> Dict[str, Any]: ...
def strip_pre(text: str) -> str: ...
def strip1_pre(text: str) -> str: ...
def should_remove_whitespace_inside(el: Any) -> bool: ...
def should_remove_whitespace_outside(el: Any) -> bool: ...
def _is_block_content_element(el: Any) -> bool: ...
def _prev_block_content_sibling(el: Any) -> Any: ...
def _next_block_content_sibling(el: Any) -> Any: ...

class MarkdownConverter:
    class DefaultOptions:
        autolinks: bool
        bs4_options: Union[str, Dict[str, Any]]
        bullets: str
        code_language: str
        code_language_callback: Optional[Callable[[Tag], Optional[str]]]
        convert: Optional[List[str]]
        default_title: bool
        escape_asterisks: bool
        escape_underscores: bool
        escape_misc: bool
        heading_style: str
        keep_inline_images_in: List[str]
        newline_style: str
        strip: Optional[List[str]]
        strip_document: Optional[str]
        strip_pre: Optional[str]
        strong_em_symbol: str
        sub_symbol: str
        sup_symbol: str
        table_infer_header: bool
        wrap: bool
        wrap_width: int

    class Options(DefaultOptions): ...

    options: Dict[str, Any]
    convert_fn_cache: Dict[str, Any]

    def __init__(self, **options: Any) -> None: ...
    def convert(self, html: str) -> str: ...
    def convert_soup(self, soup: BeautifulSoup) -> str: ...
    def process_element(self, node: Any, parent_tags: Optional[Set[str]] = ...) -> str: ...
    def process_tag(self, node: Tag, parent_tags: Optional[Set[str]] = ...) -> str: ...
    def process_text(self, el: Any, parent_tags: Optional[Set[str]] = ...) -> str: ...
    def convert__document_(self, el: Tag, text: str, parent_tags: Set[str]) -> str: ...
    def get_conv_fn_cached(self, tag_name: str) -> Optional[Callable[[Tag, str, Set[str]], str]]: ...
    def get_conv_fn(self, tag_name: str) -> Optional[Callable[[Tag, str, Set[str]], str]]: ...
    def should_convert_tag(self, tag: str) -> bool: ...
    def escape(self, text: str, parent_tags: Set[str]) -> str: ...
    def underline(self, text: str, pad_char: str) -> str: ...
    def convert_hN(self, n: int, el: Tag, text: str, parent_tags: Set[str]) -> str: ...
    def __getattr__(self, name: str) -> Callable[[Tag, str, Set[str]], str]: ...

def markdownify(
    html: str,
    autolinks: bool = ...,
    bs4_options: Union[str, Dict[str, Any]] = ...,
    bullets: str = ...,
    code_language: str = ...,
    code_language_callback: Optional[Callable[[Tag], Optional[str]]] = ...,
    convert: Optional[List[str]] = ...,
    default_title: bool = ...,
    escape_asterisks: bool = ...,
    escape_underscores: bool = ...,
    escape_misc: bool = ...,
    heading_style: str = ...,
    keep_inline_images_in: List[str] = ...,
    newline_style: str = ...,
    strip: Optional[List[str]] = ...,
    strip_document: Optional[str] = ...,
    strip_pre: Optional[str] = ...,
    strong_em_symbol: str = ...,
    sub_symbol: str = ...,
    sup_symbol: str = ...,
    table_infer_header: bool = ...,
    wrap: bool = ...,
    wrap_width: int = ...,
) -> str: ...
