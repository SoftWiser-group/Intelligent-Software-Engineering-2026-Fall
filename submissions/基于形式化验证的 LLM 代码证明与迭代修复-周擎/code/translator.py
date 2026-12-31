"""Translate C code and contracts into Boogie."""

import copy
import json
import math
import re

from pycparser import c_ast

_TRANSLATOR_RESERVED_IDENTIFIERS = frozenset({"true", "false", "result"})

_C_INTEGER_MACRO_VALUES = {
    "LARGE_INT": 1000000,
    "MAX_INT": 2147483647,
    "INT_MAX": 2147483647,
    "INT_MIN": -2147483648,
    "UINT_MAX": 4294967295,
}

_C_REAL_SQRT_BUILTINS = frozenset(
    {
        "sqrt",
        "sqrtf",
        "sqrtl",
        "__builtin_sqrt",
        "__builtin_sqrtf",
        "__builtin_sqrtl",
    }
)

_C_INTEGER_ABS_BUILTINS = frozenset(
    {
        "abs",
        "labs",
        "llabs",
        "imaxabs",
        "__builtin_abs",
        "__builtin_labs",
        "__builtin_llabs",
    }
)
_C_REAL_ABS_BUILTINS = frozenset(
    {
        "fabs",
        "fabsf",
        "fabsl",
        "__builtin_fabs",
        "__builtin_fabsf",
        "__builtin_fabsl",
    }
)
_C_GENERIC_MIN_BUILTINS = frozenset({"min", "MIN"})
_C_GENERIC_MAX_BUILTINS = frozenset({"max", "MAX"})
_C_REAL_MIN_BUILTINS = frozenset({"fmin", "fminf", "fminl"})
_C_REAL_MAX_BUILTINS = frozenset({"fmax", "fmaxf", "fmaxl"})
_C_ASCII_PREDICATE_BUILTINS = frozenset(
    {
        "isalnum",
        "isalpha",
        "isblank",
        "iscntrl",
        "isdigit",
        "isgraph",
        "islower",
        "isprint",
        "ispunct",
        "isspace",
        "isupper",
        "isxdigit",
    }
)
_C_ASCII_CASE_BUILTINS = frozenset({"tolower", "toupper"})
_C_SCALAR_BUILTINS = frozenset().union(
    _C_INTEGER_ABS_BUILTINS,
    _C_REAL_ABS_BUILTINS,
    _C_GENERIC_MIN_BUILTINS,
    _C_GENERIC_MAX_BUILTINS,
    _C_REAL_MIN_BUILTINS,
    _C_REAL_MAX_BUILTINS,
    _C_ASCII_PREDICATE_BUILTINS,
    _C_ASCII_CASE_BUILTINS,
)

_C_STDBOOL_TOKEN_RE = re.compile(
    r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\b(?:bool|true|false)\b',
    flags=re.DOTALL,
)

_C_IDENTIFIER_OR_LITERAL_RE = re.compile(
    r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\b[A-Za-z_]\w*\b',
    flags=re.DOTALL,
)


def _normalize_c_stdbool_tokens(text, *, replace_bool=True):

    replacements = {"true": "1", "false": "0"}
    if replace_bool:
        replacements["bool"] = "int"

    def replace(match):
        token = match.group(0)
        return replacements.get(token, token)

    return _C_STDBOOL_TOKEN_RE.sub(replace, text)


def _replace_c_identifiers(text, replacements):

    def replace(match):
        token = match.group(0)
        return replacements.get(token, token)

    return _C_IDENTIFIER_OR_LITERAL_RE.sub(replace, text)


def _matching_macro_parenthesis(text, open_index):
    depth = 0
    quote = None
    escaped = False
    for index in range(open_index, len(text)):
        char = text[index]
        if quote is not None:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in {'"', "'"}:
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return index
    return None


def _split_macro_arguments(value):
    if not value.strip():
        return []
    arguments = []
    start = 0
    depths = {"(": 0, "[": 0, "{": 0}
    matching = {")": "(", "]": "[", "}": "{"}
    quote = None
    escaped = False
    for index, char in enumerate(value):
        if quote is not None:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in {'"', "'"}:
            quote = char
        elif char in depths:
            depths[char] += 1
        elif char in matching:
            opener = matching[char]
            depths[opener] = max(0, depths[opener] - 1)
        elif char == "," and not any(depths.values()):
            arguments.append(value[start:index].strip())
            start = index + 1
    arguments.append(value[start:].strip())
    return arguments


def _expand_function_macro(text, name, parameters, body):

    output = []
    index = 0
    while index < len(text):
        char = text[index]
        if char in {'"', "'"}:
            quote = char
            end = index + 1
            escaped = False
            while end < len(text):
                current = text[end]
                if escaped:
                    escaped = False
                elif current == "\\":
                    escaped = True
                elif current == quote:
                    end += 1
                    break
                end += 1
            output.append(text[index:end])
            index = end
            continue
        if char.isalpha() or char == "_":
            end = index + 1
            while end < len(text) and (text[end].isalnum() or text[end] == "_"):
                end += 1
            identifier = text[index:end]
            call_open = end
            while call_open < len(text) and text[call_open].isspace():
                call_open += 1
            if identifier == name and call_open < len(text) and text[call_open] == "(":
                call_close = _matching_macro_parenthesis(text, call_open)
                if call_close is not None:
                    arguments = _split_macro_arguments(text[call_open + 1 : call_close])
                    if len(arguments) == len(parameters):
                        replacement = _replace_c_identifiers(
                            body,
                            dict(zip(parameters, arguments)),
                        )
                        output.append(replacement)
                        index = call_close + 1
                        continue
            output.append(text[index:end])
            index = end
            continue
        output.append(char)
        index += 1
    return "".join(output)


def _expand_c_macros(text, object_macros, function_macros):

    for _ in range(100):
        expanded = text
        for name, (parameters, body) in function_macros.items():
            expanded = _expand_function_macro(expanded, name, parameters, body)
        expanded = _replace_c_identifiers(expanded, object_macros)
        if expanded == text:
            return expanded
        text = expanded
    raise ValueError("C macro expansion exceeded 100 passes")


def _boogie_storage_identifier(name):

    if name in _TRANSLATOR_RESERVED_IDENTIFIERS:
        return name + "_c"
    return name


def strip_comments(text):
    pattern = r'("(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')|//[^\n]*|/\*.*?\*/'
    return re.sub(pattern, lambda m: m.group(1) or " ", text, flags=re.S)


def preprocess_code(text):

    uses_c_stdbool = bool(
        re.search(r'(?m)^\s*#\s*include\s*[<"]stdbool\.h[>"]', text)
        or re.search(r"\b(?:bool|true|false)\b", text)
    )
    defines_bool_type = bool(
        re.search(r"\btypedef\b[^;]*\bbool\s*;", text, flags=re.DOTALL)
    )

    text = strip_comments(text)

    text = re.sub(r"__attribute__\s*\(\(.*\)\)", "", text)
    text = re.sub(r"void\s*\*\s*malloc\s*\(.*?\)\s*;", "", text)

    text = re.sub(r"\\\r?\n", " ", text)

    lines = text.split("\n")

    cleaned_lines = []
    in_extern_block = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("extern "):
            in_extern_block = True

        if not in_extern_block:
            cleaned_lines.append(line)

        if in_extern_block and stripped.endswith(";"):
            in_extern_block = False

    text = "\n".join(cleaned_lines)

    lines = text.split("\n")

    new_lines = []

    object_macros = {}
    function_macros = {}
    for line in lines:
        stripped = line.strip()

        if not stripped:
            continue

        if stripped.startswith("#define"):
            definition = re.fullmatch(
                r"#define\s+([A-Za-z_]\w*)(\(([^)]*)\))?\s*(.*)",
                stripped,
            )
            if definition:
                name = definition.group(1)
                parameter_group = definition.group(2)
                body = definition.group(4)
                if parameter_group is None:
                    object_macros[name] = body
                else:
                    parameters = [
                        item.strip()
                        for item in (definition.group(3) or "").split(",")
                        if item.strip()
                    ]
                    if all(re.fullmatch(r"[A-Za-z_]\w*", item) for item in parameters):
                        function_macros[name] = (parameters, body)
            continue

        if stripped.startswith("#undef"):
            parts = stripped.split()
            if len(parts) == 2:
                object_macros.pop(parts[1], None)
                function_macros.pop(parts[1], None)
            continue

        if stripped.startswith("#"):
            continue

        if stripped.startswith("extern"):
            continue

        line = _expand_c_macros(line, object_macros, function_macros)

        new_lines.append(line)

    text = "\n".join(new_lines)
    if uses_c_stdbool:
        text = _normalize_c_stdbool_tokens(
            text,
            replace_bool=not defines_bool_type,
        )
    return text


BV32_PRELUDE = """// 32-bit C integer value semantics
function {:builtin "(_ int2bv 32)"} cora_int_to_bv32(int) returns (bv32);
function {:builtin "bv2int"} cora_bv32_to_uint(bv32) returns (int);
function {:inline true} cora_bv32_to_sint(value: bv32) returns (int) {
  if cora_bv32_to_uint(value) < 2147483648 then cora_bv32_to_uint(value)
  else cora_bv32_to_uint(value) - 4294967296
}
function {:bvbuiltin "bvand"} cora_bv32_and(bv32, bv32) returns (bv32);
function {:bvbuiltin "bvor"} cora_bv32_or(bv32, bv32) returns (bv32);
function {:bvbuiltin "bvxor"} cora_bv32_xor(bv32, bv32) returns (bv32);
function {:bvbuiltin "bvnot"} cora_bv32_not(bv32) returns (bv32);
function {:bvbuiltin "bvshl"} cora_bv32_shl(bv32, bv32) returns (bv32);
function {:bvbuiltin "bvlshr"} cora_bv32_lshr(bv32, bv32) returns (bv32);
function {:bvbuiltin "bvashr"} cora_bv32_ashr(bv32, bv32) returns (bv32);

function {:inline true} cora_to_uint32(value: int) returns (int) {
  cora_bv32_to_uint(cora_int_to_bv32(value))
}
function {:inline true} cora_to_int32(value: int) returns (int) {
  cora_bv32_to_sint(cora_int_to_bv32(value))
}
function {:inline true} cora_int32_and(left: int, right: int) returns (int) {
  cora_bv32_to_sint(cora_bv32_and(cora_int_to_bv32(left), cora_int_to_bv32(right)))
}
function {:inline true} cora_uint32_and(left: int, right: int) returns (int) {
  cora_bv32_to_uint(cora_bv32_and(cora_int_to_bv32(left), cora_int_to_bv32(right)))
}
function {:inline true} cora_int32_or(left: int, right: int) returns (int) {
  cora_bv32_to_sint(cora_bv32_or(cora_int_to_bv32(left), cora_int_to_bv32(right)))
}
function {:inline true} cora_uint32_or(left: int, right: int) returns (int) {
  cora_bv32_to_uint(cora_bv32_or(cora_int_to_bv32(left), cora_int_to_bv32(right)))
}
function {:inline true} cora_int32_xor(left: int, right: int) returns (int) {
  cora_bv32_to_sint(cora_bv32_xor(cora_int_to_bv32(left), cora_int_to_bv32(right)))
}
function {:inline true} cora_uint32_xor(left: int, right: int) returns (int) {
  cora_bv32_to_uint(cora_bv32_xor(cora_int_to_bv32(left), cora_int_to_bv32(right)))
}
function {:inline true} cora_int32_not(value: int) returns (int) {
  cora_bv32_to_sint(cora_bv32_not(cora_int_to_bv32(value)))
}
function {:inline true} cora_uint32_not(value: int) returns (int) {
  cora_bv32_to_uint(cora_bv32_not(cora_int_to_bv32(value)))
}
function {:inline true} cora_int32_shl(value: int, count: int) returns (int) {
  cora_bv32_to_sint(cora_bv32_shl(cora_int_to_bv32(value), cora_int_to_bv32(count)))
}
function {:inline true} cora_uint32_shl(value: int, count: int) returns (int) {
  cora_bv32_to_uint(cora_bv32_shl(cora_int_to_bv32(value), cora_int_to_bv32(count)))
}
function {:inline true} cora_int32_ashr(value: int, count: int) returns (int) {
  cora_bv32_to_sint(cora_bv32_ashr(cora_int_to_bv32(value), cora_int_to_bv32(count)))
}
function {:inline true} cora_uint32_lshr(value: int, count: int) returns (int) {
  cora_bv32_to_uint(cora_bv32_lshr(cora_int_to_bv32(value), cora_int_to_bv32(count)))
}"""

C_INTEGER_DIVISION_PRELUDE = """// C signed integer division truncates toward zero
function {:inline true} cora_c_abs(value: int) returns (int) {
  if value < 0 then -value else value
}
function {:inline true} cora_c_sdiv(left: int, right: int) returns (int) {
  if ((left < 0 && right < 0) || (0 <= left && 0 < right))
  then cora_c_abs(left) div cora_c_abs(right)
  else -(cora_c_abs(left) div cora_c_abs(right))
}
function {:inline true} cora_c_smod(left: int, right: int) returns (int) {
  left - cora_c_sdiv(left, right) * right
}"""


class AddressTakenVisitor(c_ast.NodeVisitor):
    def __init__(self):

        self.escaped_vars = {"global": set()}
        self.current_func = "global"

    def visit_FuncDef(self, node):
        self.current_func = node.decl.name
        self.escaped_vars[self.current_func] = set()
        self.generic_visit(node)
        self.current_func = "global"

    def visit_UnaryOp(self, node):
        if node.op == "&":
            if isinstance(node.expr, c_ast.ID):
                self.escaped_vars[self.current_func].add(node.expr.name)
        self.generic_visit(node)


class VariableAnalyzer(c_ast.NodeVisitor):
    def __init__(
        self,
        global_vars_set,
        func_params_set,
        func_locals_set,
        array_bounds=None,
    ):

        self.all_globals = global_vars_set
        self.func_params = func_params_set
        self.func_locals = func_locals_set

        self.reads = set()
        self.writes = set()
        self.declares_in_loop = set()

        self.current_loop_locals = set()

        self.array_bounds = dict(array_bounds or {})

    def _record_array_bound_reads(self, node):
        current = node
        while isinstance(current, (c_ast.ArrayRef, c_ast.StructRef)):
            current = current.name
        if not isinstance(current, c_ast.ID):
            return
        array_name = _boogie_storage_identifier(current.name)
        for bound in self.array_bounds.get(array_name, []):
            if not isinstance(bound, str):
                continue
            for identifier in re.findall(r"\b[A-Za-z_]\w*\b", bound):
                self._record_var_access(identifier, False, c_identifier=False)

    def _record_var_access(self, var_name, is_write, *, c_identifier=True):
        if c_identifier:
            var_name = _boogie_storage_identifier(var_name)

        if var_name in self.all_globals:
            return

        if var_name in self.current_loop_locals:
            return

        if var_name in self.func_params or var_name in self.func_locals:
            if is_write:
                self.writes.add(var_name)
            else:
                self.reads.add(var_name)

    def visit_ID(self, node):

        self._record_var_access(node.name, False)

    def _record_lvalue_access(self, node):

        self._record_array_bound_reads(node)
        current = node
        while True:
            if isinstance(current, c_ast.ArrayRef):
                self.visit(current.subscript)
                current = current.name
            elif isinstance(current, c_ast.StructRef):
                current = current.name
            elif isinstance(current, c_ast.UnaryOp) and current.op == "*":
                current = current.expr
            else:
                break

        if isinstance(current, c_ast.ID):
            self._record_var_access(current.name, True)
        else:
            self.visit(current)

    def visit_Assignment(self, node):

        self._record_lvalue_access(node.lvalue)

        self.visit(node.rvalue)

    def visit_UnaryOp(self, node):

        if node.op in ["p++", "++", "p--", "--"]:
            self._record_array_bound_reads(node.expr)
            curr = node.expr

            while isinstance(curr, c_ast.ArrayRef) or isinstance(curr, c_ast.StructRef):
                if isinstance(curr, c_ast.ArrayRef):
                    self.visit(curr.subscript)
                    curr = curr.name
                else:
                    curr = curr.name

            if isinstance(curr, c_ast.ID):
                self._record_var_access(curr.name, True)

        self.visit(node.expr)

    def visit_FuncCall(self, node):

        func_name = node.name.name if isinstance(node.name, c_ast.ID) else ""
        args = list(node.args.exprs) if node.args else []
        if func_name == "memset" and args:
            self._record_lvalue_access(args[0])
            for argument in args[1:]:
                self.visit(argument)
            return
        self.generic_visit(node)

    def visit_ArrayRef(self, node):
        self._record_array_bound_reads(node)
        self.visit(node.name)
        self.visit(node.subscript)

    def visit_Decl(self, node):

        local_name = _boogie_storage_identifier(node.name)
        self.declares_in_loop.add(local_name)
        self.current_loop_locals.add(local_name)

        if node.init:
            self.visit(node.init)

    def visit_Return(self, node):

        self._record_var_access("result", True, c_identifier=False)
        self._record_var_access("result", False, c_identifier=False)
        self._record_var_access("has_returned", True, c_identifier=False)
        self._record_var_access("has_returned", False, c_identifier=False)
        if node.expr:
            self.visit(node.expr)

    def visit_Goto(self, node):

        if node.name in ["out", "end", "exit", "done"]:
            self._record_var_access("has_returned", True)
            self._record_var_access("has_returned", False)

    def generic_visit(self, node):

        super().generic_visit(node)


class FunctionEffectAnalyzer(c_ast.NodeVisitor):
    EFFECT_FREE_BUILTINS = {
        "__VERIFIER_assert",
        "assume_abort_if_not",
    } | _C_SCALAR_BUILTINS

    def __init__(self, func_def, known_functions=()):
        self.locals = set()
        self.params = set()
        self.calls = set()
        self.has_direct_effect = False
        self.known_functions = set(known_functions)
        args = getattr(func_def.decl.type, "args", None)
        if args:
            self.params.update(
                param.name for param in args.params if getattr(param, "name", None)
            )

    def visit_Decl(self, node):
        if node.name and not isinstance(node.type, c_ast.FuncDecl):
            self.locals.add(node.name)
        if node.init:
            self.visit(node.init)

    def visit_Assignment(self, node):
        if isinstance(node.lvalue, c_ast.ID):
            if node.lvalue.name not in self.locals | self.params:
                self.has_direct_effect = True
        else:
            self.has_direct_effect = True
        self.visit(node.rvalue)

    def visit_UnaryOp(self, node):
        if node.op in {"p++", "p--", "++", "--"}:
            if not isinstance(node.expr, c_ast.ID):
                self.has_direct_effect = True
            elif node.expr.name not in self.locals | self.params:
                self.has_direct_effect = True
        self.generic_visit(node)

    def visit_FuncCall(self, node):
        name = node.name.name if isinstance(node.name, c_ast.ID) else None
        if name and (
            name not in self.EFFECT_FREE_BUILTINS or name in self.known_functions
        ):
            self.calls.add(name)
        if node.args:
            self.visit(node.args)


class CToBoogieVisitor(c_ast.NodeVisitor):
    def __init__(self, specs_json_str, entry_function=None):
        self.smoke_test = False

        self.entry_function = entry_function
        self.func_ret_types = {}
        self.func_ret_unsigned = {}
        self.indent_level = 0
        self.output_global = []
        self.output = []
        self.boogie_axioms = []
        self.tmp_count = 0

        self.current_decls = []
        self.current_stmts = []
        self.global_inits = []
        self.var_types = {}
        self.ptr_target_types = {}
        self.var_unsigned = {}
        self.ptr_target_unsigned = {}
        self.pointer_vars = set()

        self.array_vars = set()
        self.array_bounds = {}
        self.array_element_types = {}
        self.array_unsigned = {}
        self.escaped_scalar_vars = set()
        self.function_array_param_indices = {}
        self.function_array_param_types = {}
        self.pure_functions = set()
        self.snapshot_array_vars = set()
        self.typedef_env = {}
        self.typedef_unsigned = {}
        self.struct_env = {}
        self.typedef_is_ptr = set()
        self.all_globals = set()
        self.current_modifies = set()
        self.vis_vars = set()
        self.loop_counter = 0

        self.continue_context_stack = []
        self.loop_continue_epilogues = {}
        self.call_counter = 0
        self.bitvector_helpers_used = False
        self.c_integer_division_helpers_used = False

        self.extracted_procedures = []

        self.current_func_params = set()
        self.current_func_locals = set()
        self.loop_specs = {}
        self.proof_predicates = []
        self.emitted_safety_checks = set()
        try:
            if isinstance(specs_json_str, dict):
                raw_map = specs_json_str
            else:
                clean_json = (
                    specs_json_str.replace("```json", "").replace("```", "").strip()
                )
                raw_map = json.loads(clean_json)

            if "global" in raw_map:
                global_defs = raw_map["global"]
                if isinstance(global_defs, list):
                    self.boogie_axioms = global_defs
                elif isinstance(global_defs, str):
                    self.boogie_axioms = [global_defs]

            proof_predicates = raw_map.get("__cora_proof_predicates", [])
            if isinstance(proof_predicates, list):
                self.proof_predicates = [
                    copy.deepcopy(item)
                    for item in proof_predicates
                    if isinstance(item, dict)
                ]

            for loop_id, specs in raw_map.items():
                if loop_id in {
                    "global",
                    "__cora_proof_predicates",
                    "__cora_proof_ensures",
                }:
                    continue
                if specs is None:
                    specs = {}
                processed_spec = {"requires": [], "ensures": [], "invariants": []}
                for key in ["requires", "ensures", "invariants"]:
                    k_list = specs.get(key, [])
                    if isinstance(k_list, str):
                        k_list = [k_list]
                    if k_list:
                        cleaned_list = [i for i in k_list]

                        final_list = []
                        for expr in cleaned_list:
                            expr = re.sub(
                                r"(?<![A-Za-z0-9_])(\d+(?:\.\d+)?e[+-]?\d+)"
                                r"(?![A-Za-z0-9_.])",
                                r"\1.0",
                                expr,
                            )

                            final_list.append(expr)

                        if "real" in str(self.var_types.values()):
                            processed_spec[key] = [
                                expr.replace("%", " mod ") for expr in final_list
                            ]
                        else:
                            processed_spec[key] = [
                                expr.replace("/", " div ").replace("%", " mod ")
                                for expr in final_list
                            ]
                    else:
                        processed_spec[key] = ["true"]
                self.loop_specs[str(loop_id)] = processed_spec
        except (ValueError, AttributeError, TypeError) as error:
            raise ValueError("Invalid verification contract") from error

    @staticmethod
    def _get_spec_clauses(specs, key):

        value = specs.get(key, ["true"])
        if isinstance(value, str):
            value = [value]
        return value or ["true"]

    @classmethod
    def _format_spec_clauses(cls, keyword, specs, key):
        return "\n".join(
            f"  {keyword} {clause};" for clause in cls._get_spec_clauses(specs, key)
        )

    @staticmethod
    def _split_boogie_arguments(arguments):
        values = []
        current = []
        depth = 0
        pairs = {"(": ")", "[": "]", "{": "}"}
        closing = set(pairs.values())
        for character in arguments:
            if character in pairs:
                depth += 1
            elif character in closing:
                depth -= 1
            if character == "," and depth == 0:
                values.append("".join(current).strip())
                current = []
            else:
                current.append(character)
        if current or arguments.strip():
            values.append("".join(current).strip())
        return values

    @staticmethod
    def _strip_balanced_outer_parentheses(expression):
        value = expression.strip()
        while value.startswith("(") and value.endswith(")"):
            depth = 0
            whole = True
            for index, character in enumerate(value):
                if character == "(":
                    depth += 1
                elif character == ")":
                    depth -= 1
                    if depth == 0 and index != len(value) - 1:
                        whole = False
                        break
                    if depth < 0:
                        whole = False
                        break
            if not whole or depth != 0:
                break
            value = value[1:-1].strip()
        return value

    def _materialize_proof_predicate(self, clause):

        value = self._strip_balanced_outer_parentheses(clause)
        for predicate in self.proof_predicates:
            name = predicate.get("name")
            body = predicate.get("body")
            parameters = predicate.get("parameters")
            if not isinstance(name, str) or not isinstance(body, str):
                continue
            if not isinstance(parameters, list):
                continue
            match = re.fullmatch(rf"{re.escape(name)}\s*\((.*)\)", value, re.S)
            if not match:
                continue
            arguments = self._split_boogie_arguments(match.group(1))
            if len(arguments) != len(parameters):
                continue
            expanded = body
            for parameter, argument in zip(parameters, arguments):
                formal = (
                    parameter.get("formal") if isinstance(parameter, dict) else None
                )
                if not isinstance(formal, str):
                    return None
                replacement = (
                    argument
                    if re.fullmatch(r"[A-Za-z_]\w*", argument)
                    else f"({argument})"
                )
                expanded = re.sub(rf"\b{re.escape(formal)}\b", replacement, expanded)
            return expanded
        return None

    @classmethod
    def _parse_outer_forall(cls, expression):

        value = cls._strip_balanced_outer_parentheses(expression)
        match = re.match(r"forall\b", value)
        if not match:
            return None

        header_start = match.end()
        depth = 0
        separator = None
        for index in range(header_start, len(value) - 1):
            character = value[index]
            if character in "([{":
                depth += 1
            elif character in ")]}":
                depth -= 1
            elif character == ":" and value[index + 1] == ":" and depth == 0:
                separator = index
                break
        if separator is None:
            return None

        header = value[header_start:separator].strip()
        body = value[separator + 2 :].strip()
        if not header or not body:
            return None

        declarations = []
        pending_names = []
        for part in cls._split_boogie_arguments(header):
            if ":" not in part:
                name = part.strip()
                if not re.fullmatch(r"[A-Za-z_]\w*", name):
                    return None
                pending_names.append(name)
                continue
            names_text, type_text = part.split(":", 1)
            names = [*pending_names, names_text.strip()]
            pending_names = []
            boogie_type = type_text.strip()
            if not boogie_type:
                return None
            for name in names:
                if not re.fullmatch(r"[A-Za-z_]\w*", name):
                    return None
                declarations.append((name, boogie_type))
        if pending_names or not declarations:
            return None
        return declarations, body

    @classmethod
    def _specialize_forall_at_loop_indices(cls, expression, loop_indices):

        parsed = cls._parse_outer_forall(expression)
        if parsed is None:
            return []
        declarations, body = parsed
        int_positions = [
            position
            for position, (_, boogie_type) in enumerate(declarations)
            if boogie_type == "int"
        ]
        if not int_positions:
            return []

        renamed = []
        renamed_body = body
        for position, (name, boogie_type) in enumerate(declarations):
            fresh = f"cora_q_{position}"
            while re.search(rf"\b{re.escape(fresh)}\b", renamed_body):
                fresh += "_"
            renamed.append((fresh, boogie_type))
            renamed_body = re.sub(rf"\b{re.escape(name)}\b", fresh, renamed_body)

        instances = []
        for loop_index in loop_indices:
            if not re.fullmatch(r"[A-Za-z_]\w*", loop_index):
                continue
            for replacement in (
                f"({loop_index} - 1)",
                loop_index,
                f"({loop_index} + 1)",
            ):
                for position in int_positions:
                    target, _ = renamed[position]
                    specialized_body = re.sub(
                        rf"\b{re.escape(target)}\b",
                        replacement,
                        renamed_body,
                    )
                    remaining = [
                        declaration
                        for index, declaration in enumerate(renamed)
                        if index != position
                    ]
                    if remaining:
                        header = ", ".join(
                            f"{name}: {boogie_type}" for name, boogie_type in remaining
                        )
                        clause = f"(forall {header} :: {specialized_body})"
                    else:
                        clause = f"({specialized_body})"
                    if clause not in instances:
                        instances.append(clause)
        return instances

    @staticmethod
    def _quantifier_bound_identifiers(expression):
        bound = set()
        for match in re.finditer(
            r"\b(?:forall|exists)\b(.*?)::", expression, flags=re.S
        ):
            bound.update(re.findall(r"([A-Za-z_]\w*)\s*:", match.group(1)))
        return bound

    def _is_stable_loop_clause(self, clause, proc_modifies, inputs, outputs):

        if not clause or clause.strip() == "true" or "old(" in clause:
            return False
        identifiers = set(re.findall(r"\b[A-Za-z_]\w*\b", clause))
        identifiers -= self._quantifier_bound_identifiers(clause)

        if identifiers.intersection(outputs):
            return False
        if identifiers.intersection(proc_modifies):
            return False
        return True

    def _stable_loop_precondition_clauses(
        self, specs, proc_modifies, inputs, outputs, loop_indices=()
    ):
        carried = []
        procedure_requires = list(self._get_spec_clauses(specs, "requires"))
        present_predicates = {
            predicate.get("name")
            for predicate in self.proof_predicates
            if isinstance(predicate.get("name"), str)
            and any(
                re.fullmatch(
                    rf"\s*{re.escape(predicate['name'])}\s*\(.*\)\s*",
                    self._strip_balanced_outer_parentheses(clause),
                    flags=re.S,
                )
                for clause in procedure_requires
            )
        }
        for predicate in self.proof_predicates:
            if predicate.get("kind") != "derived_requires":
                continue
            implied_by = predicate.get("implied_by")
            entry_call = predicate.get("entry_call")
            if (
                isinstance(implied_by, list)
                and implied_by
                and all(name in present_predicates for name in implied_by)
                and isinstance(entry_call, str)
                and entry_call not in procedure_requires
            ):
                procedure_requires.append(entry_call)

        for clause in procedure_requires:
            candidates = [clause]
            materialized = self._materialize_proof_predicate(clause)
            if materialized and materialized != clause:
                candidates.append(materialized)

            for candidate in list(candidates):
                alias = candidate
                for variable in sorted(
                    set(inputs) - set(outputs), key=len, reverse=True
                ):
                    alias = re.sub(rf"\bin_{re.escape(variable)}\b", variable, alias)
                if alias != candidate and alias not in candidates:
                    candidates.append(alias)
            for candidate in candidates:
                if not self._is_stable_loop_clause(
                    candidate, proc_modifies, inputs, outputs
                ):
                    continue
                if candidate not in carried:
                    carried.append(candidate)
                for instance in self._specialize_forall_at_loop_indices(
                    candidate, loop_indices
                ):
                    if instance not in carried:
                        carried.append(instance)
        return carried

    def _make_indent(self):
        return "  " * self.indent_level

    def _emit(self, line):
        self.current_stmts.append(self._make_indent() + line)

    def _resolve_base_type(self, node):

        if isinstance(node, c_ast.IdentifierType):
            name = node.names[0]

            if name in self.typedef_env:
                return self.typedef_env[name]

            if "void" in node.names:
                return "void"
            if "float" in node.names or "double" in node.names:
                return "real"
            return "int"

        elif isinstance(node, c_ast.Struct):
            return f"struct {node.name}" if node.name else "struct_anon"
        elif hasattr(node, "type"):
            return self._resolve_base_type(node.type)
        return "int"

    def _is_unsigned_type(self, type_node):

        if type_node is None:
            return False
        if isinstance(type_node, c_ast.IdentifierType):
            names = list(type_node.names or [])
            if "unsigned" in names:
                return True
            for name in names:
                if name in self.typedef_unsigned:
                    return self.typedef_unsigned[name]
                lowered = name.lower()
                if (
                    lowered.startswith("uint")
                    or lowered.startswith("u_int")
                    or lowered in {"size_t", "uintptr_t", "uchar"}
                ):
                    return True
            return False
        if hasattr(type_node, "type"):
            return self._is_unsigned_type(type_node.type)
        return False

    def _base_identifier(self, node):

        current = node
        while isinstance(current, (c_ast.ArrayRef, c_ast.StructRef)):
            current = current.name
        if isinstance(current, c_ast.UnaryOp) and current.op == "*":
            current = current.expr
        return current.name if isinstance(current, c_ast.ID) else None

    def _struct_field_info(self, node):
        if not isinstance(node, c_ast.StructRef):
            return None
        struct_name = self._get_struct_name(node.name)
        return (
            self.struct_env.get(struct_name, {}).get("fields", {}).get(node.field.name)
        )

    def _expr_is_unsigned(self, node):

        if node is None:
            return False
        if isinstance(node, c_ast.Constant):
            value = str(node.value)
            if re.search(r"[uU]", value):
                return True
            clean_value = value.rstrip("uUlL")
            try:
                parsed = int(clean_value, 0)

                return parsed > 2147483647
            except ValueError:
                return False
        if isinstance(node, c_ast.ID):
            name = _boogie_storage_identifier(node.name)
            return self.var_unsigned.get(name, False)
        if isinstance(node, c_ast.Cast):
            return self._is_unsigned_type(node.to_type)
        if isinstance(node, c_ast.ArrayRef):
            base_name = self._base_identifier(node)
            return self.array_unsigned.get(
                base_name, self.ptr_target_unsigned.get(base_name, False)
            )
        if isinstance(node, c_ast.StructRef):
            field_info = self._struct_field_info(node)
            return bool(field_info and field_info.get("is_unsigned", False))
        if isinstance(node, c_ast.FuncCall):
            if isinstance(node.name, c_ast.ID):
                return self.func_ret_unsigned.get(node.name.name, False)
            return False
        if isinstance(node, c_ast.TernaryOp):
            return self._expr_is_unsigned(node.iftrue) or self._expr_is_unsigned(
                node.iffalse
            )
        if isinstance(node, c_ast.Assignment):
            return self._expr_is_unsigned(node.lvalue)
        if isinstance(node, c_ast.UnaryOp):
            if node.op in {"!", "sizeof"}:
                return False
            if node.op == "*":
                base_name = self._base_identifier(node.expr)
                return self.ptr_target_unsigned.get(base_name, False)
            return self._expr_is_unsigned(node.expr)
        if isinstance(node, c_ast.BinaryOp):
            if node.op in {"&&", "||", "<", ">", "<=", ">=", "==", "!="}:
                return False
            if node.op in {"<<", ">>"}:
                return self._expr_is_unsigned(node.left)

            return self._expr_is_unsigned(node.left) or self._expr_is_unsigned(
                node.right
            )
        return False

    def _expr_is_integer_storage(self, node):

        if isinstance(node, c_ast.ID):
            name = _boogie_storage_identifier(node.name)
            return (
                self.var_types.get(name, "int") == "int" and name not in self.array_vars
            )
        if isinstance(node, c_ast.ArrayRef):
            base_name = self._base_identifier(node)
            target = self.array_element_types.get(
                base_name, self.ptr_target_types.get(base_name, "int")
            )
            return target == "int"
        if isinstance(node, c_ast.StructRef):
            info = self._struct_field_info(node)
            return bool(
                info
                and info.get("b_type") == "int"
                and not info.get("is_ptr")
                and not info.get("is_arr")
            )
        if isinstance(node, c_ast.UnaryOp) and node.op == "*":
            base_name = self._base_identifier(node.expr)
            return self.ptr_target_types.get(base_name, "int") == "int"
        return False

    def _expr_is_real_type(self, node):

        if node is None:
            return False
        if isinstance(node, c_ast.Constant):
            return node.type in {"float", "double"}
        if isinstance(node, c_ast.ID):
            name = _boogie_storage_identifier(node.name)
            return self.var_types.get(name, "int") == "real"
        if isinstance(node, c_ast.Cast):
            return self._resolve_base_type(node.to_type) == "real"
        if isinstance(node, c_ast.ArrayRef):
            base_name = self._base_identifier(node)
            return (
                self.array_element_types.get(
                    base_name, self.ptr_target_types.get(base_name, "int")
                )
                == "real"
            )
        if isinstance(node, c_ast.StructRef):
            field_info = self._struct_field_info(node)
            return bool(field_info and field_info.get("b_type") == "real")
        if isinstance(node, c_ast.FuncCall):
            if not isinstance(node.name, c_ast.ID):
                return False
            func_name = node.name.name
            if self._is_scalar_builtin_call(func_name):
                return func_name in (
                    _C_REAL_ABS_BUILTINS | _C_REAL_MIN_BUILTINS | _C_REAL_MAX_BUILTINS
                )
            return self.func_ret_types.get(func_name, "int") == "real"
        if isinstance(node, c_ast.TernaryOp):
            return self._expr_is_real_type(node.iftrue) or self._expr_is_real_type(
                node.iffalse
            )
        if isinstance(node, c_ast.Assignment):
            return self._expr_is_real_type(node.lvalue)
        if isinstance(node, c_ast.UnaryOp):
            if node.op in {"!", "sizeof", "&"}:
                return False
            if node.op == "*":
                base_name = self._base_identifier(node.expr)
                return self.ptr_target_types.get(base_name, "int") == "real"
            return self._expr_is_real_type(node.expr)
        if isinstance(node, c_ast.BinaryOp):
            if node.op in {"&&", "||", "<", ">", "<=", ">=", "==", "!="}:
                return False
            return self._expr_is_real_type(node.left) or self._expr_is_real_type(
                node.right
            )
        return False

    def _mark_bv32_used(self):
        self.bitvector_helpers_used = True

    def _record_call_effects(self, func_name):

        if func_name in self.pure_functions:
            return
        if (
            func_name in FunctionEffectAnalyzer.EFFECT_FREE_BUILTINS
            and func_name not in self.func_ret_types
        ):
            return
        if func_name in {"reach_error", "__VERIFIER_error", "abort", "exit"}:
            return
        self.current_modifies.update(self.all_globals)

    def _is_scalar_builtin_call(self, func_name):

        return func_name in _C_SCALAR_BUILTINS and func_name not in self.func_ret_types

    @staticmethod
    def _ascii_range(value, lower, upper):
        return f"({lower} <= {value} && {value} <= {upper})"

    def _render_scalar_builtin(self, func_name, args_str, args_nodes):

        if not self._is_scalar_builtin_call(func_name):
            return None

        if func_name in _C_INTEGER_ABS_BUILTINS:
            if len(args_str) != 1:
                return None
            value = args_str[0]
            if args_nodes and self._expr_is_unsigned(args_nodes[0]):
                value = self._normalize_int32(value, False)
            safety_check = (
                f"assert {value} != -2147483648; "
                f"// [Safety] {func_name} result representable"
            )
            if safety_check not in self.emitted_safety_checks:
                self._emit(safety_check)
                self.emitted_safety_checks.add(safety_check)
            self.c_integer_division_helpers_used = True
            return f"cora_c_abs({value})"

        if func_name in _C_REAL_ABS_BUILTINS:
            if len(args_str) != 1:
                return None
            value = args_str[0]
            if not self._is_real_expr(value):
                value = self._ensure_real_literal(value)
            return f"(if {value} < 0.0 then -{value} else {value})"

        min_names = _C_GENERIC_MIN_BUILTINS | _C_REAL_MIN_BUILTINS
        max_names = _C_GENERIC_MAX_BUILTINS | _C_REAL_MAX_BUILTINS
        if func_name in min_names | max_names:
            if len(args_str) != 2:
                return None
            left, right = args_str
            force_real = func_name in _C_REAL_MIN_BUILTINS | _C_REAL_MAX_BUILTINS
            uses_real = (
                force_real or self._is_real_expr(left) or self._is_real_expr(right)
            )
            if uses_real:
                if not self._is_real_expr(left):
                    left = self._ensure_real_literal(left)
                if not self._is_real_expr(right):
                    right = self._ensure_real_literal(right)
            comparison = "<=" if func_name in min_names else ">="
            return f"(if {left} {comparison} {right} then {left} else {right})"

        if func_name in _C_ASCII_PREDICATE_BUILTINS:
            if len(args_str) != 1:
                return None
            value = args_str[0]
            digit = self._ascii_range(value, 48, 57)
            upper = self._ascii_range(value, 65, 90)
            lower = self._ascii_range(value, 97, 122)
            predicates = {
                "isalnum": f"({digit} || {upper} || {lower})",
                "isalpha": f"({upper} || {lower})",
                "isblank": f"({value} == 9 || {value} == 32)",
                "iscntrl": f"((0 <= {value} && {value} <= 31) || {value} == 127)",
                "isdigit": digit,
                "isgraph": self._ascii_range(value, 33, 126),
                "islower": lower,
                "isprint": self._ascii_range(value, 32, 126),
                "ispunct": (
                    f"({self._ascii_range(value, 33, 47)} || "
                    f"{self._ascii_range(value, 58, 64)} || "
                    f"{self._ascii_range(value, 91, 96)} || "
                    f"{self._ascii_range(value, 123, 126)})"
                ),
                "isspace": f"({value} == 32 || (9 <= {value} && {value} <= 13))",
                "isupper": upper,
                "isxdigit": (
                    f"({digit} || {self._ascii_range(value, 65, 70)} || "
                    f"{self._ascii_range(value, 97, 102)})"
                ),
            }
            return f"(if {predicates[func_name]} then 1 else 0)"

        if func_name in _C_ASCII_CASE_BUILTINS:
            if len(args_str) != 1:
                return None
            value = args_str[0]
            if func_name == "tolower":
                condition = self._ascii_range(value, 65, 90)
                converted = f"{value} + 32"
            else:
                condition = self._ascii_range(value, 97, 122)
                converted = f"{value} - 32"
            return f"(if {condition} then {converted} else {value})"

        return None

    @staticmethod
    def _zero_boogie_value(b_type, depth=0):

        if b_type.startswith("[int]"):
            index = f"__cora_memzero_{depth}"
            inner = CToBoogieVisitor._zero_boogie_value(
                b_type[len("[int]") :], depth + 1
            )
            return f"(lambda {index}: int :: {inner})"
        return "0.0" if b_type == "real" else "0"

    def _lvalue_boogie_type(self, node):

        base_name = self._base_identifier(node)
        if not base_name:
            return None
        target_type = self.var_types.get(_boogie_storage_identifier(base_name))
        if not target_type:
            return None

        indirections = 0
        current = node
        while True:
            if isinstance(current, c_ast.ArrayRef):
                indirections += 1
                current = current.name
            elif isinstance(current, c_ast.UnaryOp) and current.op == "*":
                indirections += 1
                current = current.expr
            else:
                break

        for _ in range(indirections):
            if not target_type.startswith("[int]"):
                return None
            target_type = target_type[len("[int]") :]
        return target_type

    def _emit_memset(self, args_str, args_nodes):

        if len(args_str) < 3 or len(args_nodes) < 3:
            return False
        target_node = args_nodes[0]
        if not isinstance(target_node, (c_ast.ID, c_ast.ArrayRef, c_ast.UnaryOp)):
            return False
        target = args_str[0]
        target_type = self._lvalue_boogie_type(target_node)
        if not target_type or not target_type.startswith("[int]"):
            return False

        base_name = self._base_identifier(target_node)
        if base_name in self.all_globals:
            self.current_modifies.add(base_name)
        fill_value = self._constant_int_value(args_nodes[1])
        size_node = args_nodes[2]
        is_whole_object = (
            isinstance(size_node, c_ast.UnaryOp)
            and size_node.op == "sizeof"
            and isinstance(size_node.expr, c_ast.ID)
            and _boogie_storage_identifier(size_node.expr.name) == target
        )

        if fill_value == 0 and is_whole_object:
            self._emit(f"{target} := {self._zero_boogie_value(target_type)};")
        elif fill_value == 0 and target_type in {"[int]int", "[int]real"}:
            index = f"__cora_memset_index_{self.tmp_count}"
            self.tmp_count += 1
            zero = "0.0" if target_type.endswith("real") else "0"
            count = args_str[2]
            self._emit(
                f"{target} := (lambda {index}: int :: "
                f"if 0 <= {index} && {index} < {count} "
                f"then {zero} else {target}[{index}]);"
            )
        else:
            if isinstance(target_node, c_ast.ID):
                self._emit(f"havoc {target}; // [CORA] conservative memset model")
            else:
                temporary = self._new_temp(target_type)
                self._emit(f"havoc {temporary}; // [CORA] conservative memset model")
                self._emit(f"{target} := {temporary};")
        return True

    def _array_call_outputs(self, func_name, argument_expressions):

        targets = []
        post_assignments = []
        parameter_types = self.function_array_param_types.get(func_name, {})
        for index in self.function_array_param_indices.get(func_name, []):
            if index >= len(argument_expressions):
                continue
            argument = argument_expressions[index]
            if re.fullmatch(r"[A-Za-z_]\w*", argument):
                targets.append(argument)
                continue
            target_type = parameter_types.get(index, "[int]int")
            temporary = self._new_temp(target_type)
            targets.append(temporary)
            if re.fullmatch(r"[A-Za-z_]\w*(?:\[[^\]]+\])+", argument):
                post_assignments.append(f"{argument} := {temporary};")
        return targets, post_assignments

    def _emit_procedure_call(
        self,
        func_name,
        argument_expressions,
        *,
        result_target=None,
        call_id=None,
        discarded_result=False,
    ):

        array_targets, post_assignments = self._array_call_outputs(
            func_name, argument_expressions
        )
        targets = []
        if result_target is not None:
            targets.append(result_target)
        targets.extend(array_targets)
        call_prefix = f"call {', '.join(targets)} := " if targets else "call "
        suffix = f" // CallID: {call_id}" if call_id is not None else ""
        if discarded_result:
            suffix += " (Return Discarded)"
        self._emit(
            f"{call_prefix}{func_name}({', '.join(argument_expressions)});{suffix}"
        )
        for assignment in post_assignments:
            self._emit(assignment)

    def _normalize_int32(self, expr, is_unsigned):
        self._mark_bv32_used()
        converter = "cora_to_uint32" if is_unsigned else "cora_to_int32"
        return f"{converter}({expr})"

    def _coerce_real_to_integer(self, value, target_unsigned):

        if target_unsigned:
            lower, upper = "-1.0", "4294967296.0"
        else:
            lower, upper = "-2147483649.0", "2147483648.0"
        self._emit(
            f"assert {lower} < {value} && {value} < {upper}; "
            "// [Safety] C real-to-integer conversion representable"
        )
        return f"(if {value} < 0.0 then -int(-({value})) else int({value}))"

    def _coerce_integer_assignment(self, value, source_node, target_node):

        if not self._expr_is_integer_storage(target_node):
            return value
        target_unsigned = self._expr_is_unsigned(target_node)
        if self._expr_is_real_type(source_node):
            return self._coerce_real_to_integer(value, target_unsigned)
        if target_unsigned == self._expr_is_unsigned(source_node):
            return value
        return self._normalize_int32(value, target_unsigned)

    def _coerce_integer_declaration(self, value, source_node, type_node):
        if (
            self._resolve_base_type(type_node) != "int"
            or self._is_pointer_type(type_node)
            or isinstance(type_node, c_ast.ArrayDecl)
        ):
            return value
        target_unsigned = self._is_unsigned_type(type_node)
        if self._expr_is_real_type(source_node):
            return self._coerce_real_to_integer(value, target_unsigned)
        if target_unsigned == self._expr_is_unsigned(source_node):
            return value
        return self._normalize_int32(value, target_unsigned)

    def _translate_bitvector_binary(self, node, left, right):
        op = node.op
        if op in {"<<", ">>"}:
            check = (
                f"assert 0 <= {right} && {right} < 32; "
                "// [Safety] Undefined shift count"
            )
            if check not in self.emitted_safety_checks:
                self._emit(check)
                self.emitted_safety_checks.add(check)

        self._mark_bv32_used()
        is_unsigned = self._expr_is_unsigned(node)
        prefix = "cora_uint32" if is_unsigned else "cora_int32"
        if op == "&":
            helper = f"{prefix}_and"
        elif op == "|":
            helper = f"{prefix}_or"
        elif op == "^":
            helper = f"{prefix}_xor"
        elif op == "<<":
            helper = f"{prefix}_shl"
        elif op == ">>":
            helper = "cora_uint32_lshr" if is_unsigned else "cora_int32_ashr"
        else:
            raise ValueError(f"Unsupported bv32 binary operator: {op}")
        return f"{helper}({left}, {right})"

    def _translate_integer_division(self, node, left, right, operator):

        self._emit(f"assert {right} != 0; // [Safety] C division by zero")
        if not self._expr_is_unsigned(node):
            self._emit(
                "assert !("
                f"{left} == -2147483648 && {right} == -1"
                "); // [Safety] C signed division overflow"
            )
            self.c_integer_division_helpers_used = True
            helper = "cora_c_sdiv" if operator == "/" else "cora_c_smod"
            return f"{helper}({left}, {right})"
        boogie_operator = "div" if operator == "/" else "mod"
        return f"({left} {boogie_operator} {right})"

    def _is_pointer_type(self, type_node):

        if isinstance(type_node, c_ast.PtrDecl):
            return True
        if isinstance(type_node, c_ast.TypeDecl) and isinstance(
            type_node.type, c_ast.IdentifierType
        ):
            name = type_node.type.names[0]
            if name in getattr(self, "typedef_is_ptr", set()):
                return True
        if hasattr(type_node, "type") and not isinstance(
            type_node, c_ast.IdentifierType
        ):
            return self._is_pointer_type(type_node.type)
        return False

    def _get_exit_label(self):

        proc_name = getattr(self, "current_proc_name", "default")
        return f"EXIT_{proc_name}"

    def _sizeof(self, type_node):

        if isinstance(type_node, c_ast.ArrayDecl):
            if type_node.dim:
                dim_expr = str(self._visit_expr(type_node.dim))
            else:
                dim_expr = "1"

            elem_size_expr = str(self._sizeof(type_node.type))

            if elem_size_expr == "1":
                return dim_expr
            elif dim_expr == "1":
                return elem_size_expr
            else:
                return f"({dim_expr} * {elem_size_expr})"

        elif self._is_pointer_type(type_node):
            return 1
        else:
            base = self._resolve_base_type(type_node)
            if base.startswith("struct "):
                struct_name = base.split(" ")[1]

                if struct_name in self.struct_env:
                    return self.struct_env[struct_name]["size"]
            return 1

    @classmethod
    def _constant_int_value(cls, node):

        if isinstance(node, c_ast.ID):
            return _C_INTEGER_MACRO_VALUES.get(node.name)
        if isinstance(node, c_ast.Constant) and node.type == "int":
            literal = re.sub(r"(?i)[uUlL]+$", "", node.value)
            try:
                return int(literal, 0)
            except ValueError:
                try:
                    return int(literal, 8) if literal.startswith("0") else None
                except ValueError:
                    return None
        if isinstance(node, c_ast.Cast):
            return cls._constant_int_value(node.expr)
        if isinstance(node, c_ast.UnaryOp) and node.op in {"+", "-", "~"}:
            value = cls._constant_int_value(node.expr)
            if value is None:
                return None
            return {"+": lambda x: x, "-": lambda x: -x, "~": lambda x: ~x}[node.op](
                value
            )
        if isinstance(node, c_ast.BinaryOp):
            left = cls._constant_int_value(node.left)
            right = cls._constant_int_value(node.right)
            if left is None or right is None:
                return None
            try:
                if node.op == "+":
                    return left + right
                if node.op == "-":
                    return left - right
                if node.op == "*":
                    return left * right
                if node.op == "/":
                    return int(left / right)
                if node.op == "%":
                    quotient = int(left / right)
                    return left - quotient * right
                if node.op == "<<":
                    return left << right
                if node.op == ">>":
                    return left >> right
                if node.op == "&":
                    return left & right
                if node.op == "|":
                    return left | right
                if node.op == "^":
                    return left ^ right
            except (ArithmeticError, ValueError):
                return None
        return None

    @classmethod
    def _constant_integer_sqrt_cast(cls, node):

        if not isinstance(node, c_ast.FuncCall):
            return None
        if not isinstance(node.name, c_ast.ID):
            return None
        if node.name.name not in _C_REAL_SQRT_BUILTINS:
            return None
        arguments = list(node.args.exprs) if node.args else []
        if len(arguments) != 1:
            return None
        value = cls._constant_int_value(arguments[0])
        if value is None or value < 0:
            return None
        return math.isqrt(value)

    @classmethod
    def _constant_array_elements(cls, type_node):

        if not isinstance(type_node, c_ast.ArrayDecl):
            return 1
        dimension = cls._constant_int_value(type_node.dim)
        nested = cls._constant_array_elements(type_node.type)
        if dimension is None or nested is None:
            return None
        return dimension * nested

    @classmethod
    def _is_all_zero_initializer(cls, node):

        if isinstance(node, c_ast.InitList):
            return all(cls._is_all_zero_initializer(expr) for expr in node.exprs or [])
        if isinstance(node, c_ast.Cast):
            return cls._is_all_zero_initializer(node.expr)
        if isinstance(node, c_ast.UnaryOp) and node.op in {"+", "-"}:
            return cls._is_all_zero_initializer(node.expr)
        if not isinstance(node, c_ast.Constant):
            return False
        if node.type == "int":
            return cls._constant_int_value(node) == 0
        if node.type in {"float", "double"}:
            literal = re.sub(r"(?i)[fFlL]+$", "", node.value)
            try:
                return float(literal) == 0.0
            except ValueError:
                return False
        return node.type == "char" and node.value in {"'\\0'", "'\\x00'"}

    @classmethod
    def _is_null_pointer_initializer(cls, node):
        if isinstance(node, c_ast.ID) and node.name == "NULL":
            return True
        return cls._is_all_zero_initializer(node)

    def _is_escaped(self, var_name):

        if not hasattr(self, "escaped_vars"):
            return False

        curr_func = getattr(self, "original_func_name", "global")

        if var_name in self.current_func_locals or var_name in self.current_func_params:
            return var_name in self.escaped_vars.get(curr_func, set())

        if var_name in self.all_globals:
            return any(var_name in evs for evs in self.escaped_vars.values())

        return var_name in self.escaped_vars.get(curr_func, set())

    def _register_struct(self, struct_node):

        if struct_node.decls:
            struct_name = struct_node.name
            if struct_name and struct_name not in self.struct_env:
                self.struct_env[struct_name] = {"size": 0, "fields": {}}
                current_offset = 0

                for field in struct_node.decls:
                    field_name = field.name

                    field_base_type = self._resolve_base_type(field.type)

                    is_ptr = self._is_pointer_type(field.type)
                    is_arr = isinstance(field.type, c_ast.ArrayDecl)

                    element = field.type
                    field_size = 1
                    while isinstance(element, c_ast.ArrayDecl):
                        size = self._constant_int_value(element.dim)
                        if size is None:
                            raise ValueError("Expected a fixed-size array field")
                        field_size *= size
                        element = element.type
                    field_size *= int(self._sizeof(element))

                    self.struct_env[struct_name]["fields"][field_name] = {
                        "offset": current_offset,
                        "b_type": field_base_type,
                        "is_unsigned": self._is_unsigned_type(field.type),
                        "is_ptr": is_ptr,
                        "is_arr": is_arr,
                    }
                    current_offset += field_size

                self.struct_env[struct_name]["size"] = current_offset

    def _boogie_object_type(self, type_node):

        if isinstance(type_node, (c_ast.ArrayDecl, c_ast.PtrDecl)):
            return f"[int]{self._boogie_object_type(type_node.type)}"
        base = self._resolve_base_type(type_node)
        if base.startswith("struct "):
            return "[int]int"
        return base

    def _array_dimension_expressions(self, type_node):
        dimensions = []
        current = type_node
        while isinstance(current, c_ast.ArrayDecl):
            dimensions.append(
                self._visit_expr(current.dim) if current.dim is not None else None
            )
            current = current.type
        return dimensions

    def _zero_object_expression(self, type_node, depth=0):

        if isinstance(type_node, (c_ast.ArrayDecl, c_ast.PtrDecl)):
            index = f"__cora_zero_{depth}"
            inner = self._zero_object_expression(type_node.type, depth + 1)
            return f"(lambda {index}: int :: {inner})"
        base = self._resolve_base_type(type_node)
        if base.startswith("struct "):
            index = f"__cora_field_{depth}"
            return f"(lambda {index}: int :: 0)"
        return "0.0" if base == "real" else "0"

    def _initializer_assignments(self, target, type_node, initializer, indices=()):

        if isinstance(initializer, c_ast.InitList):
            if isinstance(type_node, c_ast.ArrayDecl):
                leaf_paths = self._array_initializer_leaf_paths(type_node)
                if leaf_paths is not None:
                    assignments = []
                    cursor = 0
                    for item in initializer.exprs or []:
                        if cursor >= len(leaf_paths):
                            break
                        if isinstance(item, c_ast.InitList):
                            child_index = leaf_paths[cursor][0]
                            assignments.extend(
                                self._initializer_assignments(
                                    target,
                                    type_node.type,
                                    item,
                                    (*indices, child_index),
                                )
                            )
                            while (
                                cursor < len(leaf_paths)
                                and leaf_paths[cursor][0] == child_index
                            ):
                                cursor += 1
                            continue
                        path = leaf_paths[cursor]
                        leaf_type = type_node
                        for _ in path:
                            leaf_type = leaf_type.type
                        assignments.extend(
                            self._initializer_assignments(
                                target,
                                leaf_type,
                                item,
                                (*indices, *path),
                            )
                        )
                        cursor += 1
                    return assignments
            element_type = (
                type_node.type
                if isinstance(type_node, (c_ast.ArrayDecl, c_ast.PtrDecl))
                else type_node
            )
            assignments = []
            for index, item in enumerate(initializer.exprs or []):
                assignments.extend(
                    self._initializer_assignments(
                        target, element_type, item, (*indices, index)
                    )
                )
            return assignments
        lhs = target + "".join(f"[{index}]" for index in indices)

        if self._is_all_zero_initializer(initializer) and (
            isinstance(type_node, (c_ast.ArrayDecl, c_ast.PtrDecl))
            or self._resolve_base_type(type_node).startswith("struct ")
        ):
            return []
        value = self._visit_expr(initializer)
        if self._resolve_base_type(type_node) == "real" and not self._is_real_expr(
            value
        ):
            value = self._ensure_real_literal(value)
        return [f"{lhs} := {value};"]

    def _array_initializer_leaf_paths(self, type_node):

        if not isinstance(type_node, c_ast.ArrayDecl):
            return [()]
        dimension = self._visit_expr(type_node.dim) if type_node.dim is not None else ""
        if not re.fullmatch(r"\d+", dimension):
            return None
        inner_paths = self._array_initializer_leaf_paths(type_node.type)
        if inner_paths is None:
            return None
        return [
            (index, *inner) for index in range(int(dimension)) for inner in inner_paths
        ]

    def _get_boogie_type(self, type_node, var_name=None):

        base = self._resolve_base_type(type_node)
        is_ptr = self._is_pointer_type(type_node)
        is_arr = isinstance(type_node, c_ast.ArrayDecl)
        is_struct = base.startswith("struct ")
        is_escaped = bool(var_name and self._is_escaped(var_name))

        if var_name:
            is_array_object = is_ptr or is_arr or is_struct or is_escaped
            self.var_unsigned[var_name] = (
                base == "int"
                and not is_array_object
                and self._is_unsigned_type(type_node)
            )
            if is_array_object:
                self.array_vars.add(var_name)
                self.array_element_types[var_name] = base
                self.array_unsigned[var_name] = self._is_unsigned_type(type_node)
                self.ptr_target_types[var_name] = base
                self.ptr_target_unsigned[var_name] = self._is_unsigned_type(type_node)
                if is_ptr:
                    self.pointer_vars.add(var_name)
                if is_arr:
                    self.array_bounds[var_name] = self._array_dimension_expressions(
                        type_node
                    )

        if is_escaped and not (is_ptr or is_arr or is_struct):
            if var_name:
                self.escaped_scalar_vars.add(var_name)
            return f"[int]{base}"
        return self._boogie_object_type(type_node)

    def _get_struct_name(self, node):

        if isinstance(node, c_ast.ID):
            t = self.ptr_target_types.get(node.name, "")
            if t.startswith("struct "):
                return t.split(" ")[1]
        elif isinstance(node, c_ast.ArrayRef):
            return self._get_struct_name(node.name)
        elif isinstance(node, c_ast.UnaryOp) and node.op == "*":
            return self._get_struct_name(node.expr)

        elif isinstance(node, c_ast.StructRef):
            parent_struct = self._get_struct_name(node.name)
            if (
                parent_struct in self.struct_env
                and node.field.name in self.struct_env[parent_struct]["fields"]
            ):
                b_type = self.struct_env[parent_struct]["fields"][node.field.name][
                    "b_type"
                ]
                if b_type.startswith("struct "):
                    return b_type.split(" ")[1]
        return "UNKNOWN_STRUCT"

    def visit_Typedef(self, node):

        if hasattr(node.type, "type") and isinstance(node.type.type, c_ast.Struct):
            struct_node = node.type.type
            if not struct_node.name:
                struct_node.name = node.name
            self._register_struct(struct_node)

        base_type = self._resolve_base_type(node.type)
        self.typedef_env[node.name] = base_type
        self.typedef_unsigned[node.name] = self._is_unsigned_type(node.type)

        if self._is_pointer_type(node.type):
            self.typedef_is_ptr.add(node.name)

    def _is_real_expr(self, expr_str):

        expr_str = str(expr_str)
        if re.search(r"\d+\.\d+", expr_str):
            return True
        if "real(" in expr_str:
            return True
        words = re.findall(r"\b[a-zA-Z_]\w*\b", expr_str)
        for w in words:
            t = self.var_types.get(w, "int")
            if "real" in t:
                return True
        return False

    def _ensure_real_literal(self, expr_str):

        expr_str = str(expr_str)

        if re.fullmatch(r"-?\d+", expr_str):
            return f"{expr_str}.0"

        if "." in expr_str or expr_str.startswith("real("):
            return expr_str

        words = re.findall(r"\b[a-zA-Z_]\w*\b", expr_str)
        if words:
            all_real = True
            for w in words:
                if w in ["old"]:
                    continue
                t = self.var_types.get(w, "int")
                if "real" not in t:
                    all_real = False
                    break
            if not all_real:
                return f"real({expr_str})"

        return expr_str

    def _new_temp(self, b_type="int", is_unsigned=False):
        name = f"t{self.tmp_count}"
        self.tmp_count += 1

        self.current_decls.append(f"var {name}: {b_type};")
        self.var_types[name] = b_type
        self.var_unsigned[name] = bool(is_unsigned and b_type == "int")
        return name

    def _shifted_pointer_view(self, pointer, delta):

        index = f"__cora_ptr_index_{self.tmp_count}"
        self.tmp_count += 1
        operator = "+" if delta >= 0 else "-"
        return f"(lambda {index}: int :: {pointer}[{index} {operator} {abs(delta)}])"

    def _is_nondet_call(self, node):

        if isinstance(node, c_ast.FuncCall) and isinstance(node.name, c_ast.ID):
            name = node.name.name
            if "nondet" not in name:
                return None

            if "float" in name or "double" in name:
                return 3
            elif (
                "uint" in name
                or "bool" in name
                or "uchar" in name
                or "unsigned" in name
            ):
                return 2
            else:
                return 1

        return None

    def visit_FileAST(self, node):

        at_visitor = AddressTakenVisitor()
        at_visitor.visit(node)
        self.escaped_vars = at_visitor.escaped_vars

        for ext in node.ext:
            if isinstance(ext, c_ast.Typedef):
                self.visit(ext)

        for ext in node.ext:
            if not isinstance(ext, c_ast.FuncDef):
                continue
            args = getattr(ext.decl.type, "args", None)
            params = list(args.params) if args else []
            array_indices = [
                index
                for index, param in enumerate(params)
                if self._is_pointer_type(param.type)
                or isinstance(param.type, c_ast.ArrayDecl)
            ]
            self.function_array_param_indices[ext.decl.name] = array_indices
            self.function_array_param_types[ext.decl.name] = {
                index: self._boogie_object_type(params[index].type)
                for index in array_indices
            }

        for ext in node.ext:
            if isinstance(ext, c_ast.FuncDef):
                f_name = ext.decl.name

                raw_ret_type_node = ext.decl.type.type
                f_ret_type = self._get_boogie_type(raw_ret_type_node)
                self.func_ret_types[f_name] = f_ret_type
                self.func_ret_unsigned[f_name] = self._is_unsigned_type(
                    raw_ret_type_node
                )
        effect_info = {}
        known_functions = {
            ext.decl.name for ext in node.ext if isinstance(ext, c_ast.FuncDef)
        }
        for ext in node.ext:
            if isinstance(ext, c_ast.FuncDef):
                analyzer = FunctionEffectAnalyzer(ext, known_functions)
                analyzer.visit(ext.body)
                effect_info[ext.decl.name] = analyzer
        changed = True
        while changed:
            changed = False
            for name, info in effect_info.items():
                if name in self.pure_functions or info.has_direct_effect:
                    continue
                if all(
                    call in self.pure_functions
                    or call in FunctionEffectAnalyzer.EFFECT_FREE_BUILTINS
                    for call in info.calls
                    if call in known_functions
                ) and all(
                    call in known_functions
                    or call in FunctionEffectAnalyzer.EFFECT_FREE_BUILTINS
                    for call in info.calls
                ):
                    self.pure_functions.add(name)
                    changed = True
        for ext in node.ext:
            if isinstance(ext, c_ast.FuncDef):
                self.visit(ext)
            elif isinstance(ext, c_ast.Typedef):
                self.visit(ext)

            elif isinstance(ext, c_ast.Decl):
                if isinstance(ext.type, c_ast.FuncDecl):
                    continue

                if isinstance(ext.type, c_ast.Struct):
                    self._register_struct(ext.type)

                if not ext.name:
                    continue

                var_name = ext.name
                is_escaped = self._is_escaped(var_name)
                var_name = _boogie_storage_identifier(var_name)

                self.all_globals.add(var_name)

                boogie_type = self._get_boogie_type(ext.type, var_name=var_name)
                self.var_types[var_name] = boogie_type
                self.output_global.append(f"var {var_name}: {boogie_type};")

                base_type = self._resolve_base_type(ext.type)
                is_ptr = self._is_pointer_type(ext.type)
                is_arr = isinstance(ext.type, c_ast.ArrayDecl)
                is_array_object = (
                    is_arr or is_ptr or base_type.startswith("struct ") or is_escaped
                )

                if ext.init:
                    if is_array_object:
                        self.global_inits.append(
                            f"  {var_name} := {self._zero_object_expression(ext.type)};"
                        )
                        if isinstance(ext.init, c_ast.InitList):
                            self.global_inits.extend(
                                "  " + line
                                for line in self._initializer_assignments(
                                    var_name, ext.type, ext.init
                                )
                            )
                        elif is_ptr and self._is_null_pointer_initializer(ext.init):
                            pass
                        elif is_escaped and not (is_arr or is_ptr):
                            val = self._visit_expr(ext.init)
                            self.global_inits.append(f"  {var_name}[0] := {val};")
                        else:
                            val = self._visit_expr(ext.init)
                            self.global_inits.append(f"  {var_name} := {val};")
                    else:
                        val = self._visit_expr(ext.init)
                        if "real" in boogie_type:
                            val = self._ensure_real_literal(val)
                        else:
                            val = self._coerce_integer_declaration(
                                val, ext.init, ext.type
                            )
                        self.global_inits.append(f"  {var_name} := {val};")
                else:
                    if is_array_object:
                        self.global_inits.append(
                            f"  {var_name} := {self._zero_object_expression(ext.type)};"
                        )
                    else:
                        zero = "0.0" if "real" in boogie_type else "0"
                        self.global_inits.append(f"  {var_name} := {zero};")

    def visit_FuncDef(self, node):
        self.vis_vars = set()
        self.array_bounds = {
            name: bounds
            for name, bounds in self.array_bounds.items()
            if name in self.all_globals
        }

        self.var_types = {
            k: v
            for k, v in self.var_types.items()
            if k in self.all_globals or k.startswith("Struct_")
        }
        self.ptr_target_types = {
            k: v for k, v in self.ptr_target_types.items() if k in self.all_globals
        }
        self.var_unsigned = {
            k: v for k, v in self.var_unsigned.items() if k in self.all_globals
        }
        self.ptr_target_unsigned = {
            k: v for k, v in self.ptr_target_unsigned.items() if k in self.all_globals
        }
        self.pointer_vars = {
            name for name in self.pointer_vars if name in self.all_globals
        }
        self.array_vars = {k for k in self.array_vars if k in self.all_globals}
        self.array_element_types = {
            k: v for k, v in self.array_element_types.items() if k in self.all_globals
        }
        self.array_unsigned = {
            k: v for k, v in self.array_unsigned.items() if k in self.all_globals
        }
        self.escaped_scalar_vars = {
            k for k in self.escaped_scalar_vars if k in self.all_globals
        }

        self.current_modifies = set()
        self.current_decls = []
        self.current_stmts = []
        self.current_func_params = set()
        self.current_func_locals = set()

        func_name = node.decl.name

        self.current_proc_name = func_name

        self.original_func_name = func_name

        ignored_funcs = [
            "__VERIFIER_assert",
            "__VERIFIER_error",
            "reach_error",
            "assume_abort_if_not",
            "__VERIFIER_nondet_int",
            "__VERIFIER_nondet_uint",
            "__VERIFIER_nondet_bool",
            "printf",
            "exit",
            "abort",
        ]
        if func_name in ignored_funcs or func_name.startswith("__VERIFIER_"):
            return

        top_level_entries = {"main", "codenet_solve"}
        if self.entry_function:
            top_level_entries.add(self.entry_function)
        if func_name in top_level_entries:
            for init_stmt in self.global_inits:
                self._emit(init_stmt)

                g_name = init_stmt.strip().split(" ")[0]
                g_name = g_name.split("[")[0]

                if g_name in self.all_globals:
                    self.current_modifies.add(g_name)

        params = []
        param_init_stmts = []
        array_param_names = []
        if node.decl.type.args:
            for param in node.decl.type.args.params:
                source_p_name = param.name
                if source_p_name:
                    p_name = _boogie_storage_identifier(source_p_name)
                    self.vis_vars.add(p_name)

                    p_type = self._get_boogie_type(param.type, var_name=p_name)

                    self.var_types[p_name] = p_type
                    self.current_func_params.add(p_name)
                    if p_type.startswith("["):
                        array_param_names.append(p_name)

                    params.append(f"in_{p_name}: {p_type}")

                    if not p_type.startswith("["):
                        self.current_decls.append(f"var {p_name}: {p_type};")

                    param_init_stmts.append(f"{p_name} := in_{p_name};")

        params_str = ", ".join(params)

        ret_type = self.func_ret_types.get(func_name, "int")
        is_void = ret_type == "void"

        self.current_func_ret_type = ret_type
        self.current_func_ret_unsigned = self.func_ret_unsigned.get(func_name, False)

        self.var_types["result"] = "int" if is_void else ret_type

        sig = f"procedure {func_name}({params_str})"
        return_items = []
        if not is_void:
            return_items.append(f"result: {ret_type}")

        return_items.extend(
            f"{name}: {self.var_types[name]}" for name in array_param_names
        )
        if return_items:
            sig += f" returns ({', '.join(return_items)})"

        specs = self.loop_specs.get(func_name, {})

        sig += "\n" + self._format_spec_clauses("requires", specs, "requires")
        sig += "\n" + self._format_spec_clauses("ensures", specs, "ensures")
        self.indent_level += 1

        self.current_decls.append("var has_returned: int;")
        self._emit("has_returned := 0;")
        self.current_func_locals.add("has_returned")

        if is_void:
            self.current_decls.append("var result: int;")
        self.current_func_locals.add("result")

        for stmt in param_init_stmts:
            self._emit(stmt)

        self._hook_proc_entry(func_name)

        if node.body:
            self.visit(node.body)

        self.indent_level -= 1

        self._emit(f"{self._get_exit_label()}:")
        self.indent_level += 1
        self._hook_proc_exit(func_name)
        self._emit("return;")
        self.indent_level -= 1

        if self.current_modifies:
            mods = ", ".join(self.current_modifies)
            sig += f"\nmodifies {mods};"

        self.output.append(sig)
        self.output.append("{")

        for decl in self.current_decls:
            self.output.append("  " + decl)

        if self.smoke_test:
            self.output.append(
                "  assert false; // [SMOKE TEST] Check for Vacuous Truth"
            )

        for stmt in self.current_stmts:
            self.output.append(stmt)
        self.output.append("}")

    def visit_Decl(self, node):

        if isinstance(node.type, c_ast.Struct):
            self._register_struct(node.type)

        if not node.name:
            return
        source_var_name = node.name
        is_escaped = self._is_escaped(source_var_name)
        var_name = _boogie_storage_identifier(source_var_name)

        if not isinstance(node.type, c_ast.FuncDecl):
            self.vis_vars.add(var_name)

        is_already_declared = var_name in self.current_func_locals
        self.current_func_locals.add(var_name)
        is_arr = isinstance(node.type, c_ast.ArrayDecl)

        boogie_type = self._get_boogie_type(node.type, var_name=var_name)

        self.var_types[var_name] = boogie_type

        if not is_already_declared:
            self.current_decls.append(f"var {var_name}: {boogie_type};")

        if node.init:
            base_type = self._resolve_base_type(node.type)
            is_ptr = self._is_pointer_type(node.type)

            if is_arr or (base_type.startswith("struct ") and not is_ptr):
                if isinstance(node.init, c_ast.InitList):
                    self._emit(
                        f"{var_name} := {self._zero_object_expression(node.type)};"
                    )
                    for assignment in self._initializer_assignments(
                        var_name, node.type, node.init
                    ):
                        self._emit(assignment)
                else:
                    self._emit(f"{var_name} := {self._visit_expr(node.init)};")
            elif is_ptr:
                if (
                    isinstance(node.init, c_ast.FuncCall)
                    and isinstance(node.init.name, c_ast.ID)
                    and "alloc" in node.init.name.name
                ):
                    if node.init.name.name == "calloc":
                        self._emit(
                            f"{var_name} := {self._zero_object_expression(node.type)};"
                        )
                    else:
                        self._emit(f"havoc {var_name};")
                elif self._is_null_pointer_initializer(node.init):
                    self._emit(
                        f"{var_name} := {self._zero_object_expression(node.type)};"
                    )
                else:
                    self._emit(f"{var_name} := {self._visit_expr(node.init)};")
            else:
                if (
                    self._is_nondet_call(node.init) == 1
                    or self._is_nondet_call(node.init) == 3
                ):
                    self._emit(f"havoc {node.name};")
                elif self._is_nondet_call(node.init) == 2:
                    self._emit(f"havoc {node.name};")
                    self._emit(f"assume 0 <= {node.name} && {node.name} <= 4294967295;")
                else:
                    val = (
                        ("0.0" if "real" in boogie_type else "0")
                        if self._is_all_zero_initializer(node.init)
                        else self._visit_expr(node.init)
                    )
                    if "real" in boogie_type and not self._is_real_expr(val):
                        val = self._ensure_real_literal(val)
                    elif "real" not in boogie_type:
                        val = self._coerce_integer_declaration(
                            val, node.init, node.type
                        )
                    if is_escaped:
                        zero = "0.0" if base_type == "real" else "0"
                        self._emit(
                            f"{var_name} := (lambda __cora_cell: int :: {zero});"
                        )
                        self._emit(f"{var_name}[0] := {val};")
                    else:
                        self._emit(f"{var_name} := {val};")

    def visit_Goto(self, node):

        target_name = node.name.lower()

        if (
            "error" in target_name
            or "fail" in target_name
            or "abort" in target_name
            or "_exit" in target_name
        ):
            self._emit("assert false; ")
            self._emit("assume false; // halt execution")
            return

        if target_name in [
            "out",
            "end",
            "exit",
            "done",
            "quit",
            "finish",
            "return",
            "break_out",
        ]:
            self._emit("has_returned := 1; ")
            self._emit(f"goto {self._get_exit_label()};")
            return

        self._emit(f"goto {node.name};")

    def visit_Label(self, node):

        self._emit(f"{node.name}:")

        if node.stmt:
            self.visit(node.stmt)
        else:
            self._emit("assume true; // dummy statement for label")

    def visit_Assignment(self, node):
        self.emitted_safety_checks.clear()

        lhs_type_raw = self._resolve_base_type(node.lvalue)

        if lhs_type_raw.startswith("struct "):
            lhs_value = self._visit_expr(node.lvalue)
            rhs_value = self._visit_expr(node.rvalue)
            self._emit(f"{lhs_value} := {rhs_value};")
            base_name = self._base_identifier(node.lvalue)
            if base_name in self.all_globals:
                self.current_modifies.add(base_name)
            return

        var_name = None
        if isinstance(node.lvalue, c_ast.ID):
            var_name = node.lvalue.name

        if var_name and var_name in self.all_globals:
            self.current_modifies.add(var_name)

        if isinstance(node.rvalue, c_ast.FuncCall) and not (
            isinstance(node.rvalue.name, c_ast.ID)
            and (
                self._is_scalar_builtin_call(node.rvalue.name.name)
                or node.rvalue.name.name == "memset"
            )
        ):
            func_name = ""
            if isinstance(node.rvalue.name, c_ast.ID):
                func_name = node.rvalue.name.name

            if "alloc" in func_name:
                lhs = self._visit_expr(node.lvalue)
                if func_name == "calloc":
                    target_type = self.var_types.get(
                        self._base_identifier(node.lvalue), "[int]int"
                    )
                    zero = "0.0" if target_type.endswith("real") else "0"
                    self._emit(f"{lhs} := (lambda __cora_alloc_index: int :: {zero});")
                else:
                    if isinstance(node.lvalue, c_ast.ID):
                        self._emit(f"havoc {lhs};")
                    else:
                        temp = self._new_temp("[int]int")
                        self._emit(f"havoc {temp};")
                        self._emit(f"{lhs} := {temp};")
                return

            nondet_type = self._is_nondet_call(node.rvalue)
            if nondet_type:
                lhs = self._visit_expr(node.lvalue)
                map_name = lhs.split("[")[0]
                if map_name in self.all_globals:
                    self.current_modifies.add(map_name)

                b_t = "real" if nondet_type == 3 else "int"

                if isinstance(node.lvalue, c_ast.ID):
                    self._emit(f"havoc {lhs};")
                    if nondet_type == 2:
                        self._emit(f"assume 0 <= {lhs} && {lhs} <= 4294967295;")
                else:
                    temp = self._new_temp(b_type=b_t)

                    self._emit(f"havoc {temp};")
                    if nondet_type == 2:
                        self._emit(f"assume 0 <= {temp} && {temp} <= 4294967295;")

                    self._emit(f"{lhs} := {temp};")
                return
            else:
                self._record_call_effects(func_name)

                args_str = []
                if node.rvalue.args:
                    for arg in node.rvalue.args.exprs:
                        args_str.append(self._visit_expr(arg))

                lhs = self._visit_expr(node.lvalue)

                current_call_id = str(self.call_counter)
                self.call_counter += 1
                self._hook_pre_call(current_call_id, func_name)

                return_unsigned = self.func_ret_unsigned.get(func_name, False)
                needs_coercion = self._expr_is_integer_storage(
                    node.lvalue
                ) and return_unsigned != self._expr_is_unsigned(node.lvalue)
                call_target = lhs
                if needs_coercion:
                    call_target = self._new_temp(
                        b_type=self.func_ret_types.get(func_name, "int"),
                        is_unsigned=return_unsigned,
                    )
                self._emit_procedure_call(
                    func_name,
                    args_str,
                    result_target=call_target,
                    call_id=current_call_id,
                )
                self._hook_post_call(current_call_id, func_name, return_var=call_target)
                if needs_coercion:
                    coerced = self._normalize_int32(
                        call_target, self._expr_is_unsigned(node.lvalue)
                    )
                    self._emit(f"{lhs} := {coerced};")
                return

        rhs = self._visit_expr(node.rvalue)
        lhs = self._visit_expr(node.lvalue)

        map_name = lhs.split("[")[0]
        if map_name in self.all_globals:
            self.current_modifies.add(map_name)

        if node.op == "=":
            if self._expr_is_integer_storage(node.lvalue):
                rhs = self._coerce_integer_assignment(rhs, node.rvalue, node.lvalue)
            else:
                is_real_lhs = self._is_real_expr(lhs)
                is_real_rhs = self._is_real_expr(rhs)
                if is_real_lhs and not is_real_rhs:
                    rhs = self._ensure_real_literal(rhs)
            self._emit(f"{lhs} := {rhs};")
        else:
            math_op = node.op[:-1]

            is_real_lhs = self._is_real_expr(lhs)
            is_real_rhs = self._is_real_expr(rhs)
            if self._expr_is_integer_storage(node.lvalue) and self._expr_is_real_type(
                node.rvalue
            ):
                real_lhs = self._ensure_real_literal(lhs)
                if not is_real_rhs:
                    rhs = self._ensure_real_literal(rhs)
                value = f"({real_lhs} {math_op} {rhs})"
                value = self._coerce_real_to_integer(
                    value, self._expr_is_unsigned(node.lvalue)
                )
                self._emit(f"{lhs} := {value};")
                return
            if math_op in {"&", "|", "^", "<<", ">>"}:
                binary_node = c_ast.BinaryOp(
                    op=math_op, left=node.lvalue, right=node.rvalue
                )
                value = self._translate_bitvector_binary(binary_node, lhs, rhs)
                value = self._coerce_integer_assignment(value, binary_node, node.lvalue)
                self._emit(f"{lhs} := {value};")
                return
            if is_real_lhs or is_real_rhs:
                if not is_real_rhs:
                    rhs = self._ensure_real_literal(rhs)
                if math_op == "/":
                    math_op = "/"
            else:
                if math_op in {"/", "%"}:
                    binary_node = c_ast.BinaryOp(
                        op=math_op, left=node.lvalue, right=node.rvalue
                    )
                    value = self._translate_integer_division(
                        binary_node, lhs, rhs, math_op
                    )
                    self._emit(f"{lhs} := {value};")
                    return
            self._emit(f"{lhs} := ({lhs} {math_op} {rhs});")

    def _ensure_bool(self, node, expr_str):

        if expr_str in ["true", "false"]:
            return expr_str

        if expr_str.startswith("(if ") and expr_str.endswith(" then 1 else 0)"):
            return expr_str[4:-15]

        return f"({expr_str} != 0)"

    def _translate_short_circuit_binary(self, node):

        left = self._visit_expr(node.left)
        left_bool = self._ensure_bool(node.left, left)
        original_stmts = self.current_stmts
        original_checks = set(self.emitted_safety_checks)

        right_stmts = []
        self.current_stmts = right_stmts
        self.emitted_safety_checks = set(original_checks)
        try:
            right = self._visit_expr(node.right)
            right_bool = self._ensure_bool(node.right, right)
        finally:
            self.current_stmts = original_stmts

            self.emitted_safety_checks = original_checks

        if not right_stmts:
            return f"(if ({left_bool} {node.op} {right_bool}) then 1 else 0)"

        result = self._new_temp("int")
        self._emit(f"if ({left_bool})")
        self._emit("{")
        self.indent_level += 1
        if node.op == "||":
            self._emit(f"{result} := 1;")
        else:
            for statement in right_stmts:
                self._emit(statement.strip())
            self._emit(f"{result} := (if {right_bool} then 1 else 0);")
        self.indent_level -= 1
        self._emit("}")
        self._emit("else")
        self._emit("{")
        self.indent_level += 1
        if node.op == "||":
            for statement in right_stmts:
                self._emit(statement.strip())
            self._emit(f"{result} := (if {right_bool} then 1 else 0);")
        else:
            self._emit(f"{result} := 0;")
        self.indent_level -= 1
        self._emit("}")
        return result

    def _visit_expr(self, node):

        if isinstance(node, c_ast.BinaryOp):
            if node.op in {"&&", "||"}:
                return self._translate_short_circuit_binary(node)

            left = self._visit_expr(node.left)
            right = self._visit_expr(node.right)
            op = node.op
            left_is_map = bool(
                isinstance(node.left, c_ast.ID)
                and self.var_types.get(
                    _boogie_storage_identifier(node.left.name), ""
                ).startswith("[")
            )
            right_is_map = bool(
                isinstance(node.right, c_ast.ID)
                and self.var_types.get(
                    _boogie_storage_identifier(node.right.name), ""
                ).startswith("[")
            )
            if left_is_map and not right_is_map and op in {"+", "-"}:
                view_index = f"__cora_shift_{self.tmp_count}"
                shifted_index = (
                    f"{right} + {view_index}"
                    if op == "+"
                    else f"{view_index} - {right}"
                )
                return f"(lambda {view_index}: int :: {left}[{shifted_index}])"
            if (left_is_map or right_is_map) and op in {"==", "!="}:
                other = node.right if left_is_map else node.left
                if isinstance(other, c_ast.Constant) and str(other.value) == "0":
                    truth = op == "!="
                    return f"(if {'true' if truth else 'false'} then 1 else 0)"
            is_real_left = self._is_real_expr(left)
            is_real_right = self._is_real_expr(right)

            if op in {"&", "|", "^", "<<", ">>"}:
                if is_real_left or is_real_right:
                    raise TypeError(
                        f"C bitwise operator {op} cannot be applied to real values"
                    )
                return self._translate_bitvector_binary(node, left, right)

            if is_real_left or is_real_right:
                if not is_real_left:
                    left = self._ensure_real_literal(left)
                if not is_real_right:
                    right = self._ensure_real_literal(right)
                if op == "/":
                    op = "/"
            else:
                if op in {"/", "%"}:
                    return self._translate_integer_division(node, left, right, op)

            if op in ["&&", "||"]:
                left = self._ensure_bool(node.left, left)
                right = self._ensure_bool(node.right, right)
                return f"(if ({left} {op} {right}) then 1 else 0)"

            if op in ["<", ">", "<=", ">=", "==", "!="]:
                return f"(if ({left} {op} {right}) then 1 else 0)"
            return f"({left} {op} {right})"

        elif isinstance(node, c_ast.Constant):
            val = str(node.value)

            if node.type not in ["float", "double", "char", "string"]:
                clean_val = val.rstrip("uUlL")
                try:
                    val = str(int(clean_val, 0))
                except ValueError:
                    pass

            if node.type in ["float", "double"]:
                val = val.rstrip("fFlL")
                if "e" in val:
                    if "." not in val.split("e")[0]:
                        val = val.replace("e", ".0e")
                    elif "." not in val:
                        val = val + ".0"
                elif "." not in val:
                    val += ".0"

                if val.endswith("."):
                    val += "0"
            return val
        elif isinstance(node, c_ast.ID):
            if node.name == "NULL":
                return "0"

            if node.name in _C_INTEGER_MACRO_VALUES:
                return str(_C_INTEGER_MACRO_VALUES[node.name])
            source_var_name = node.name
            var_name = _boogie_storage_identifier(source_var_name)
            if var_name in self.escaped_scalar_vars:
                return f"{var_name}[0]"

            if (
                var_name not in self.all_globals
                and var_name not in self.current_func_locals
                and var_name not in self.current_func_params
                and not var_name.startswith("in_")
                and var_name not in self.var_types
            ):
                self.all_globals.add(var_name)
                self.var_types[var_name] = "int"
                self.output_global.append(f"var {var_name}: int;")

            return var_name
        elif isinstance(node, c_ast.Cast):
            target_base = self._resolve_base_type(node.to_type)
            if target_base == "int" and not self._is_pointer_type(node.to_type):
                constant_sqrt = self._constant_integer_sqrt_cast(node.expr)
                if constant_sqrt is not None:
                    return str(constant_sqrt)

            value = self._visit_expr(node.expr)

            if target_base == "int" and not self._is_pointer_type(node.to_type):
                return self._normalize_int32(
                    value, self._is_unsigned_type(node.to_type)
                )
            return value

        elif isinstance(node, c_ast.TernaryOp):
            cond_str = self._visit_expr(node.cond)
            cond_str = self._ensure_bool(node.cond, cond_str)

            original_stmts = self.current_stmts
            original_checks = set(self.emitted_safety_checks)

            true_stmts = []
            self.current_stmts = true_stmts
            self.emitted_safety_checks = set(original_checks)
            try:
                iftrue_str = self._visit_expr(node.iftrue)
            finally:
                self.current_stmts = original_stmts

            false_stmts = []
            self.current_stmts = false_stmts
            self.emitted_safety_checks = set(original_checks)
            try:
                iffalse_str = self._visit_expr(node.iffalse)
            finally:
                self.current_stmts = original_stmts
                self.emitted_safety_checks = original_checks

            is_real_t = self._is_real_expr(iftrue_str)
            is_real_f = self._is_real_expr(iffalse_str)
            if is_real_t or is_real_f:
                if not is_real_t:
                    iftrue_str = self._ensure_real_literal(iftrue_str)
                if not is_real_f:
                    iffalse_str = self._ensure_real_literal(iffalse_str)

            if true_stmts or false_stmts:
                result_temp = self._new_temp(
                    "real" if is_real_t or is_real_f else "int"
                )
                self._emit(f"if ({cond_str})")
                self._emit("{")
                self.indent_level += 1
                for statement in true_stmts:
                    self._emit(statement.strip())
                self._emit(f"{result_temp} := {iftrue_str};")
                self.indent_level -= 1
                self._emit("}")
                self._emit("else")
                self._emit("{")
                self.indent_level += 1
                for statement in false_stmts:
                    self._emit(statement.strip())
                self._emit(f"{result_temp} := {iffalse_str};")
                self.indent_level -= 1
                self._emit("}")
                return result_temp

            return f"(if {cond_str} then {iftrue_str} else {iffalse_str})"

        elif isinstance(node, c_ast.ArrayRef):
            arr_base = self._visit_expr(node.name)
            subscript = self._visit_expr(node.subscript)

            base_name = self._base_identifier(node)
            depth = 0
            current = node
            while isinstance(current, c_ast.ArrayRef):
                depth += 1
                current = current.name
            bounds = self.array_bounds.get(base_name, [])
            if depth <= len(bounds) and bounds[depth - 1] is not None:
                array_size = bounds[depth - 1]
                safe_bound = (
                    f"assert 0 <= {subscript} && {subscript} < {array_size}; "
                    "// [Safety] Array bounds"
                )
                if safe_bound not in self.emitted_safety_checks:
                    self._emit(safe_bound)
                    self.emitted_safety_checks.add(safe_bound)
            return f"{arr_base}[{subscript}]"

        elif isinstance(node, c_ast.StructRef):
            base_expr = self._visit_expr(node.name)
            field_name = node.field.name
            struct_name = self._get_struct_name(node.name)

            offset = 0
            if (
                struct_name in self.struct_env
                and field_name in self.struct_env[struct_name]["fields"]
            ):
                field_info = self.struct_env[struct_name]["fields"][field_name]
                offset = field_info["offset"]

            if node.type == "->":
                base_expr = f"{base_expr}[0]"
            return f"{base_expr}[{offset}]"

        elif isinstance(node, c_ast.UnaryOp):
            if node.op == "sizeof":
                return (
                    str(self._sizeof(node.expr.type))
                    if hasattr(node.expr, "type")
                    else "1"
                )

            if node.op == "&":
                if isinstance(node.expr, c_ast.ID):
                    return _boogie_storage_identifier(node.expr.name)
                if isinstance(node.expr, c_ast.ArrayRef):
                    base = self._visit_expr(node.expr.name)
                    index = self._visit_expr(node.expr.subscript)
                    view_index = f"__cora_view_{self.tmp_count}"
                    return (
                        f"(lambda {view_index}: int :: {base}[{index} + {view_index}])"
                    )
                return self._visit_expr(node.expr)

            if node.op == "*":
                ptr_expr = self._visit_expr(node.expr)
                return f"{ptr_expr}[0]"

            var_name = self._visit_expr(node.expr)

            if node.op in ["p++", "p--", "++", "--"]:
                modified_name = var_name.split("[", 1)[0]
                if modified_name in self.all_globals:
                    self.current_modifies.add(modified_name)
                if modified_name in self.pointer_vars:
                    old_pointer = None
                    if node.op in {"p++", "p--"}:
                        old_pointer = self._new_temp(
                            self.var_types.get(modified_name, "[int]int")
                        )
                        self._emit(f"{old_pointer} := {var_name};")
                    delta = 1 if node.op in {"p++", "++"} else -1
                    self._emit(
                        f"{var_name} := {self._shifted_pointer_view(var_name, delta)};"
                    )
                    return old_pointer or var_name

            is_real_value = self._is_real_expr(var_name)
            step = "1.0" if is_real_value else "1"

            if node.op == "p++":
                temp = self._new_temp("real" if is_real_value else "int")
                self._emit(f"{temp} := {var_name};")
                self._emit(f"{var_name} := {var_name} + {step};")
                return temp
            elif node.op == "p--":
                temp = self._new_temp("real" if is_real_value else "int")
                self._emit(f"{temp} := {var_name};")
                self._emit(f"{var_name} := {var_name} - {step};")
                return temp

            elif node.op == "++":
                self._emit(f"{var_name} := {var_name} + {step};")
                return var_name
            elif node.op == "--":
                self._emit(f"{var_name} := {var_name} - {step};")
                return var_name

            elif node.op == "-":
                return f"-{var_name}"
            elif node.op == "!":
                if var_name.startswith("(if ") and var_name.endswith(" then 1 else 0)"):
                    inner = var_name[4:-15]
                    return f"(if (!{inner}) then 1 else 0)"
                else:
                    zero_str = "0.0" if self._is_real_expr(var_name) else "0"
                    return f"(if ({var_name} == {zero_str}) then 1 else 0)"
            elif node.op == "~":
                self._mark_bv32_used()
                helper = (
                    "cora_uint32_not"
                    if self._expr_is_unsigned(node)
                    else "cora_int32_not"
                )
                return f"{helper}({var_name})"

        elif isinstance(node, c_ast.Assignment):
            rhs = self._visit_expr(node.rvalue)
            lhs = self._visit_expr(node.lvalue)

            map_name = lhs.split("[")[0]
            if map_name in self.all_globals:
                self.current_modifies.add(map_name)

            if node.op == "=":
                if self._expr_is_integer_storage(node.lvalue):
                    rhs = self._coerce_integer_assignment(rhs, node.rvalue, node.lvalue)
                else:
                    is_real_lhs = self._is_real_expr(lhs)
                    is_real_rhs = self._is_real_expr(rhs)
                    if is_real_lhs and not is_real_rhs:
                        rhs = self._ensure_real_literal(rhs)
                self._emit(f"{lhs} := {rhs};")
            else:
                math_op = node.op[:-1]
                is_real_lhs = self._is_real_expr(lhs)
                is_real_rhs = self._is_real_expr(rhs)
                if self._expr_is_integer_storage(
                    node.lvalue
                ) and self._expr_is_real_type(node.rvalue):
                    real_lhs = self._ensure_real_literal(lhs)
                    if not is_real_rhs:
                        rhs = self._ensure_real_literal(rhs)
                    value = f"({real_lhs} {math_op} {rhs})"
                    value = self._coerce_real_to_integer(
                        value, self._expr_is_unsigned(node.lvalue)
                    )
                    self._emit(f"{lhs} := {value};")
                    return lhs
                if math_op in {"&", "|", "^", "<<", ">>"}:
                    binary_node = c_ast.BinaryOp(
                        op=math_op, left=node.lvalue, right=node.rvalue
                    )
                    value = self._translate_bitvector_binary(binary_node, lhs, rhs)
                    value = self._coerce_integer_assignment(
                        value, binary_node, node.lvalue
                    )
                    self._emit(f"{lhs} := {value};")
                    return lhs
                if is_real_lhs or is_real_rhs:
                    if not is_real_rhs:
                        rhs = self._ensure_real_literal(rhs)
                    if math_op == "/":
                        math_op = "/"
                else:
                    if math_op in {"/", "%"}:
                        binary_node = c_ast.BinaryOp(
                            op=math_op, left=node.lvalue, right=node.rvalue
                        )
                        value = self._translate_integer_division(
                            binary_node, lhs, rhs, math_op
                        )
                        self._emit(f"{lhs} := {value};")
                        return lhs
                self._emit(f"{lhs} := ({lhs} {math_op} {rhs});")

            return lhs

        elif isinstance(node, c_ast.FuncCall):
            func_name = ""
            if isinstance(node.name, c_ast.ID):
                func_name = node.name.name

            nondet_type = self._is_nondet_call(node)
            if nondet_type:
                b_t = "real" if nondet_type == 3 else "int"
                temp = self._new_temp(b_type=b_t)

                self._emit(f"havoc {temp};")
                if nondet_type == 2:
                    self._emit(f"assume 0 <= {temp} && {temp} <= 4294967295;")
                return temp
            elif "alloc" in func_name:
                temp = self._new_temp("[int]int")
                if func_name == "calloc":
                    self._emit(f"{temp} := (lambda __cora_alloc_index: int :: 0);")
                else:
                    self._emit(f"havoc {temp};")
                return temp
            else:
                args_str = []
                args_nodes = []
                if node.args:
                    for arg in node.args.exprs:
                        args_nodes.append(arg)
                        args_str.append(self._visit_expr(arg))

                builtin_expr = self._render_scalar_builtin(
                    func_name, args_str, args_nodes
                )
                if builtin_expr is not None:
                    return builtin_expr
                if func_name == "memset" and self._emit_memset(args_str, args_nodes):
                    return args_str[0]

                self._record_call_effects(func_name)

                func_name = node.name.name if isinstance(node.name, c_ast.ID) else ""
                actual_ret_type = self.func_ret_types.get(func_name, "int")

                ret_temp = self._new_temp(
                    b_type=actual_ret_type,
                    is_unsigned=self.func_ret_unsigned.get(func_name, False),
                )
                current_call_id = str(self.call_counter)
                self.call_counter += 1

                self._hook_pre_call(current_call_id, func_name)
                self._emit_procedure_call(
                    func_name,
                    args_str,
                    result_target=ret_temp,
                    call_id=current_call_id,
                )
                self._hook_post_call(current_call_id, func_name, return_var=ret_temp)

                return ret_temp

        return "UNKNOWN"

    def visit_UnaryOp(self, node):

        var_name = self._visit_expr(node.expr)

        if node.op in ["p++", "p--", "++", "--"]:
            modified_name = var_name.split("[", 1)[0]
            if modified_name in self.all_globals:
                self.current_modifies.add(modified_name)
            if modified_name in self.pointer_vars:
                delta = 1 if node.op in ["p++", "++"] else -1
                self._emit(
                    f"{var_name} := {self._shifted_pointer_view(var_name, delta)};"
                )
                return

            is_real_value = self._is_real_expr(var_name)
            step = "1.0" if is_real_value else "1"

            if node.op in ["p++", "++"]:
                self._emit(f"{var_name} := {var_name} + {step};")
            elif node.op in ["p--", "--"]:
                self._emit(f"{var_name} := {var_name} - {step};")

    def visit_TernaryOp(self, node):

        self.emitted_safety_checks.clear()
        self._visit_expr(node)

    def visit_Break(self, node):
        self._emit("break;")

    def visit_Continue(self, node):
        if not self.continue_context_stack:
            raise ValueError("continue statement encountered outside a loop")
        context = self.continue_context_stack[-1]
        context["used"] = True
        self._emit(f"goto {context['label']};")

    def _analyze_loop_node(self, analyzer, node):

        analyzer.visit(node)
        epilogue = self.loop_continue_epilogues.get(id(node))
        if epilogue is not None:
            analyzer.visit(epilogue)

    def _begin_continue_context(self, node, current_id):
        context = {
            "label": f"CONTINUE_loop_{current_id}",
            "epilogue": self.loop_continue_epilogues.get(id(node)),
            "used": False,
        }
        self.continue_context_stack.append(context)
        return context

    def _finish_continue_context(self, context):
        if (
            not self.continue_context_stack
            or self.continue_context_stack[-1] is not context
        ):
            raise RuntimeError("corrupt continue context stack")
        self.continue_context_stack.pop()
        if context["used"]:
            self._emit(f"{context['label']}:")
            self._emit("assume true; // [CORA] continue target")
        if context["epilogue"] is not None:
            self.visit(context["epilogue"])

    def visit_If(self, node):
        self.emitted_safety_checks.clear()
        cond_str = self._visit_expr(node.cond)
        cond_str = self._ensure_bool(node.cond, cond_str)

        self._emit(f"if ({cond_str})")
        self._emit("{")
        self.indent_level += 1
        if node.iftrue:
            self.visit(node.iftrue)
        self.indent_level -= 1
        self._emit("}")

        if node.iffalse:
            self._emit("else")
            self._emit("{")
            self.indent_level += 1
            self.visit(node.iffalse)
            self.indent_level -= 1
            self._emit("}")

    def visit_While(self, node):
        self.emitted_safety_checks.clear()

        analyzer = VariableAnalyzer(
            self.all_globals,
            self.current_func_params,
            self.current_func_locals,
            self.array_bounds,
        )

        self._analyze_loop_node(analyzer, node)

        actual_writes = analyzer.writes.copy()
        if "has_returned" in actual_writes:
            actual_writes.add("result")

        inputs = sorted(list(analyzer.reads | actual_writes))
        outputs = sorted(list(actual_writes))

        visible_vars = analyzer.reads.union(analyzer.writes)
        inputs = sorted(list(analyzer.reads | analyzer.writes))

        outputs = sorted(list(analyzer.writes))

        main_stmts = self.current_stmts
        main_decls = self.current_decls
        main_modifies = self.current_modifies
        main_vis_vars = self.vis_vars.copy()
        main_func_locals = self.current_func_locals.copy()
        main_proc_name = getattr(self, "current_proc_name", "default")

        proc_stmts = []
        proc_decls = []
        proc_modifies = set()

        self.current_stmts = proc_stmts
        self.current_decls = proc_decls
        self.current_modifies = proc_modifies

        self.vis_vars = set(inputs)

        self.current_func_locals = set(inputs)

        current_id = str(self.loop_counter)
        self.loop_counter += 1
        proc_name = f"loop_{current_id}"
        self.current_proc_name = proc_name
        specs = self.loop_specs.get(f"loop_{current_id}", {})
        inv_clauses = self._get_spec_clauses(specs, "invariants")

        original_stmts = self.current_stmts

        captured_stmts = []
        self.current_stmts = captured_stmts
        cond_str = self._visit_expr(node.cond)
        cond_str = self._ensure_bool(node.cond, cond_str)
        loop_indices = [
            variable
            for variable in outputs
            if self.var_types.get(variable, "int") == "int"
            and re.search(rf"\b{re.escape(variable)}\b", cond_str)
        ]

        for variable in outputs:
            if (
                self.var_types.get(variable, "int") == "int"
                and re.search(
                    r"(?:^|_)(?:i|j|k|idx|index|pos|position|record)$",
                    variable,
                )
                and variable not in loop_indices
            ):
                loop_indices.append(variable)

        self.current_stmts = original_stmts

        for stmt in captured_stmts:
            self._emit(stmt.strip())
        self._hook_insert_snap_entry(current_id, visible_vars)

        self._emit(f"while ({cond_str})")
        invariant_stmt_start = len(proc_stmts)
        for invariant_clause in inv_clauses:
            self._emit(f"invariant {invariant_clause};")
        invariant_stmt_end = len(proc_stmts)
        self._emit("{")
        self.indent_level += 1
        self._hook_insert_snap_head(current_id, visible_vars)

        continue_context = self._begin_continue_context(node, current_id)
        if node.stmt:
            self.visit(node.stmt)
        self._finish_continue_context(continue_context)

        for stmt in captured_stmts:
            self._emit(stmt.strip())

        self._hook_insert_snap_body(current_id, visible_vars)
        self.indent_level -= 1
        self._emit("}")
        self._hook_insert_snap_done(current_id, visible_vars)

        carried_clauses = self._stable_loop_precondition_clauses(
            specs, proc_modifies, inputs, outputs, loop_indices
        )
        carried_set = set(carried_clauses)
        final_invariant_lines = []
        emitted_invariants = set()
        for carried_clause in carried_clauses:
            final_invariant_lines.append(
                self._make_indent()
                + f"free invariant {carried_clause}; "
                + "// [CORA] Stable procedure precondition"
            )
            emitted_invariants.add(carried_clause)
        for invariant_clause in inv_clauses:
            if invariant_clause in emitted_invariants:
                continue
            prefix = (
                "free invariant" if invariant_clause in carried_set else "invariant"
            )
            final_invariant_lines.append(
                self._make_indent() + f"{prefix} {invariant_clause};"
            )
            emitted_invariants.add(invariant_clause)

            proof_candidates = [invariant_clause]
            materialized = self._materialize_proof_predicate(invariant_clause)
            if materialized and materialized not in proof_candidates:
                proof_candidates.append(materialized)
            for proof_candidate in proof_candidates:
                derived_clauses = []
                if proof_candidate != invariant_clause:
                    derived_clauses.append(proof_candidate)
                derived_clauses.extend(
                    self._specialize_forall_at_loop_indices(
                        proof_candidate, loop_indices
                    )
                )
                for derived_clause in derived_clauses:
                    if derived_clause in emitted_invariants:
                        continue
                    final_invariant_lines.append(
                        self._make_indent()
                        + f"free invariant {derived_clause}; "
                        + "// [CORA] Derived from checked loop invariant"
                    )
                    emitted_invariants.add(derived_clause)
        proc_stmts[invariant_stmt_start:invariant_stmt_end] = final_invariant_lines

        self.current_stmts = main_stmts
        self.current_decls = main_decls
        self.current_modifies = main_modifies
        self.vis_vars = main_vis_vars
        self.current_func_locals = main_func_locals
        self.current_proc_name = main_proc_name

        in_params_list = []
        for v in inputs:
            v_type = self.var_types.get(v, "int")
            in_params_list.append(f"in_{v}: {v_type}")
        in_params_str = ", ".join(in_params_list)

        out_params_list = []
        for v in outputs:
            v_type = self.var_types.get(v, "int")
            out_params_list.append(f"{v}: {v_type}")
        out_params_str = ", ".join(out_params_list)

        init_shadow_vars = []
        for v in inputs:
            init_shadow_vars.append(f"  {v} := in_{v};")
            if v not in outputs:
                v_type = self.var_types.get(v, "int")

                proc_decls.append(f"var {v}: {v_type};")

        modifies_str = ""
        if proc_modifies:
            modifies_str = f"modifies {', '.join(sorted(proc_modifies))};"

            self.current_modifies.update(proc_modifies)

        if "has_returned" in outputs:
            proc_stmts.append(f"EXIT_{proc_name}:")
            proc_stmts.append("  return;")

        smoke_str = (
            "  assert false; // [SMOKE TEST] Check for Vacuous Truth\n"
            if self.smoke_test
            else ""
        )
        requires_code = self._format_spec_clauses("requires", specs, "requires")
        ensures_code = self._format_spec_clauses("ensures", specs, "ensures")

        proc_code = f"""
procedure {proc_name}({in_params_str}) returns ({out_params_str})
  {modifies_str}
{requires_code}
{ensures_code}
{{
{chr(10).join(["  " + d for d in proc_decls])}

{smoke_str}{chr(10).join(init_shadow_vars)}

{chr(10).join(proc_stmts)}
}}
"""
        self.extracted_procedures.append(proc_code)

        args = ", ".join(inputs)
        rets = ", ".join(outputs)
        self._hook_insert_snap_call(current_id, visible_vars)
        if rets:
            self._emit(f"call {rets} := {proc_name}({args});")
        else:
            self._emit(f"call {proc_name}({args});")
        self._hook_insert_snap_called(current_id, visible_vars)

        if "has_returned" in outputs:
            self._emit("if ((has_returned == 1))")
            self._emit("{")
            self.indent_level += 1
            self._emit(f"goto {self._get_exit_label()};")
            self.indent_level -= 1
            self._emit("}")

    def _hook_insert_snap_call(self, current_id, visible_vars):
        pass

    def _hook_insert_snap_called(self, current_id, visible_vars):
        pass

    def _hook_insert_snap_entry(self, current_id, visible_vars):
        pass

    def _hook_insert_snap_head(self, current_id, visible_vars):
        pass

    def _hook_insert_snap_body(self, current_id, visible_vars):
        pass

    def _hook_insert_snap_done(self, current_id, visible_vars):
        pass

    def visit_For(self, node):

        if node.init:
            self.visit(node.init)

        new_block_items = []

        if node.stmt:
            if isinstance(node.stmt, c_ast.Compound):
                if node.stmt.block_items:
                    new_block_items.extend(node.stmt.block_items)
            else:
                new_block_items.append(node.stmt)

        new_body = c_ast.Compound(block_items=new_block_items, coord=node.coord)

        new_cond = node.cond if node.cond else c_ast.Constant(type="int", value="1")

        fake_while_node = c_ast.While(cond=new_cond, stmt=new_body, coord=node.coord)

        if node.next is not None:
            self.loop_continue_epilogues[id(fake_while_node)] = node.next
        try:
            self.visit_While(fake_while_node)
        finally:
            self.loop_continue_epilogues.pop(id(fake_while_node), None)

    def visit_FuncCall(self, node):
        self.emitted_safety_checks.clear()
        func_name = ""

        if isinstance(node.name, c_ast.ID):
            func_name = node.name.name
        args_nodes = []
        args_str = []
        if node.args:
            for arg in node.args.exprs:
                args_nodes.append(arg)
                args_str.append(self._visit_expr(arg))

        builtin_expr = self._render_scalar_builtin(func_name, args_str, args_nodes)
        if builtin_expr is not None:
            return
        if func_name == "memset" and self._emit_memset(args_str, args_nodes):
            return

        self._record_call_effects(func_name)

        if func_name in ["__VERIFIER_assert", "___SL_ASSERT"]:
            if args_nodes:
                cond = self._ensure_bool(args_nodes[0], args_str[0])
                self._emit(f"assert {cond};")
            else:
                self._emit("assert true;")

        elif func_name == "assume_abort_if_not":
            if args_nodes:
                cond = self._ensure_bool(args_nodes[0], args_str[0])
                self._emit(f"assume {cond};")

        elif func_name == "__VERIFIER_error" or func_name == "reach_error":
            self._emit("assert false;")

        elif func_name in ["abort", "exit"]:
            self._emit("assume false; // halt execution")
            return

        elif func_name == "free":
            return

        else:
            current_call_id = str(self.call_counter)
            self.call_counter += 1

            self._hook_pre_call(current_call_id, func_name)

            ret_type = self.func_ret_types.get(func_name, "void")

            if ret_type != "void":
                dummy_temp = self._new_temp(
                    b_type=ret_type,
                    is_unsigned=self.func_ret_unsigned.get(func_name, False),
                )
                self._emit_procedure_call(
                    func_name,
                    args_str,
                    result_target=dummy_temp,
                    call_id=current_call_id,
                    discarded_result=True,
                )
                self._hook_post_call(current_call_id, func_name, return_var=dummy_temp)
            else:
                self._emit_procedure_call(func_name, args_str, call_id=current_call_id)
                self._hook_post_call(current_call_id, func_name)

    def _hook_proc_entry(self, proc_name):
        pass

    def _hook_proc_exit(self, proc_name):
        pass

    def _hook_pre_call(self, call_id, callee_name):
        pass

    def _hook_post_call(self, call_id, callee_name, return_var=None):
        pass

    def visit_Return(self, node):
        self.emitted_safety_checks.clear()
        if node.expr:
            return_type = getattr(self, "current_func_ret_type", "int")
            if return_type.startswith("[") and self._is_null_pointer_initializer(
                node.expr
            ):
                val = self._zero_boogie_value(return_type)
            else:
                val = self._visit_expr(node.expr)
            if return_type == "real":
                if not self._is_real_expr(val):
                    val = self._ensure_real_literal(val)
            elif return_type == "int" and getattr(
                self, "current_func_ret_unsigned", False
            ) != self._expr_is_unsigned(node.expr):
                val = self._normalize_int32(
                    val, getattr(self, "current_func_ret_unsigned", False)
                )
            self._emit(f"result := {val};")

        self._emit("has_returned := 1;")
        self._emit(f"goto {self._get_exit_label()};")

    def get_code(self):
        axioms_code = "\n".join(self.boogie_axioms)

        if self.bitvector_helpers_used:
            axioms_code = BV32_PRELUDE + "\n" + axioms_code
        if self.c_integer_division_helpers_used:
            axioms_code = C_INTEGER_DIVISION_PRELUDE + "\n" + axioms_code

        global_code = "\n".join(self.output_global)

        procs_code = "\n".join(self.extracted_procedures)

        main_code = "\n".join(self.output)

        return axioms_code + "\n" + global_code + "\n" + procs_code + "\n" + main_code


def trans_c_to_boogie(ast, invariants, smoke_test=False, entry_function=None):
    translator = CToBoogieVisitor(invariants, entry_function=entry_function)
    translator.smoke_test = smoke_test
    translator.visit(ast)
    return (
        translator.get_code(),
        translator.var_types,
        translator.snapshot_array_vars,
        translator.struct_env,
    )
