"""Restricted Python expression compiler for data type maps."""

import ast
import operator

_AST_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.BitAnd: operator.and_,
    ast.BitOr: operator.or_,
    ast.BitXor: operator.xor,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.LShift: operator.lshift,
    ast.Mod: operator.mod,
    ast.Mult: operator.mul,
    ast.RShift: operator.rshift,
    ast.Sub: operator.sub,
}

_AST_COMPARE_OPERATORS = {
    ast.Eq: operator.eq,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.In: lambda left, right: left in right,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.NotEq: operator.ne,
    ast.NotIn: lambda left, right: left not in right,
}

_AST_UNARY_OPERATORS = {
    ast.Invert: operator.invert,
    ast.Not: operator.not_,
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _CompileBinOp(node):
    """Compiles an AST binary operation node into a callable evaluator.

    Args:
      node (ast.BinOp): binary operation AST node.

    Returns:
      callable: evaluator accepting a namespace dict.

    Raises:
      ValueError: if the binary operator is unsupported.
    """
    binary_operator = _AST_BINARY_OPERATORS.get(type(node.op))
    if binary_operator is None:
        operator_name = type(node.op).__name__
        raise ValueError(f"Unsupported binary operator: {operator_name:s}")

    if isinstance(node.op, (ast.Mult, ast.LShift, ast.RShift)):
        left_eval = _CompileExpressionNode(node.left)
        right_eval = _CompileExpressionNode(node.right)
        is_shift = isinstance(node.op, (ast.LShift, ast.RShift))
        operator_name = type(node.op).__name__

        def _EvalCheckedBinOp(namespace):
            left_value = left_eval(namespace)
            right_value = right_eval(namespace)
            if (
                not isinstance(left_value, (int, float))
                or isinstance(left_value, bool)
                or not isinstance(right_value, (int, float))
                or isinstance(right_value, bool)
            ):
                raise ValueError(f"Unsupported operand types for {operator_name:s}")
            if is_shift and (right_value < 0 or right_value > 128):
                raise ValueError(f"Shift count out of range: {right_value!s}")
            return binary_operator(left_value, right_value)

        return _EvalCheckedBinOp

    if isinstance(node.right, ast.Constant):
        left_eval = _CompileExpressionNode(node.left)
        right_const = node.right.value

        def _EvalBinOpConstRight(namespace):
            return binary_operator(left_eval(namespace), right_const)

        return _EvalBinOpConstRight

    if isinstance(node.left, ast.Constant):
        left_const = node.left.value
        right_eval = _CompileExpressionNode(node.right)

        def _EvalBinOpConstLeft(namespace):
            return binary_operator(left_const, right_eval(namespace))

        return _EvalBinOpConstLeft

    left_eval = _CompileExpressionNode(node.left)
    right_eval = _CompileExpressionNode(node.right)

    def _EvalBinOp(namespace):
        return binary_operator(left_eval(namespace), right_eval(namespace))

    return _EvalBinOp


def _CompileCompare(node):
    """Compiles an AST comparison node into a callable evaluator.

    Args:
      node (ast.Compare): comparison AST node.

    Returns:
      callable: evaluator accepting a namespace dict.

    Raises:
      ValueError: if a comparison operator is unsupported.
    """
    left_eval = _CompileExpressionNode(node.left)
    if len(node.ops) == 1:
        compare_operator = _AST_COMPARE_OPERATORS.get(type(node.ops[0]))
        if compare_operator is None:
            operator_name = type(node.ops[0]).__name__
            raise ValueError(f"Unsupported comparison operator: {operator_name:s}")

        comparator_node = node.comparators[0]
        if isinstance(comparator_node, ast.Constant):
            right_const = comparator_node.value

            def _EvalSingleCompareConst(namespace):
                return compare_operator(left_eval(namespace), right_const)

            return _EvalSingleCompareConst

        right_eval = _CompileExpressionNode(comparator_node)

        def _EvalSingleCompare(namespace):
            return compare_operator(left_eval(namespace), right_eval(namespace))

        return _EvalSingleCompare

    comparisons = []
    for comparator_op, comparator_node in zip(node.ops, node.comparators):
        compare_operator = _AST_COMPARE_OPERATORS.get(type(comparator_op))
        if compare_operator is None:
            operator_name = type(comparator_op).__name__
            raise ValueError(f"Unsupported comparison operator: {operator_name:s}")
        comparisons.append((compare_operator, _CompileExpressionNode(comparator_node)))

    comparisons_tuple = tuple(comparisons)

    def _EvalChainedCompare(namespace):
        left_value = left_eval(namespace)
        for compare_operator, right_eval in comparisons_tuple:
            right_value = right_eval(namespace)
            if not compare_operator(left_value, right_value):
                return False
            left_value = right_value
        return True

    return _EvalChainedCompare


def _CompileExpressionNode(node):
    """Compiles a restricted Python AST expression node into a safe callable.

    Args:
      node (ast.AST): AST node to compile.

    Returns:
      callable: evaluator accepting a namespace dict.

    Raises:
      ValueError: if the expression contains an unsupported node or attribute.
    """
    if isinstance(node, ast.Expression):
        return _CompileExpressionNode(node.body)

    if isinstance(node, ast.Constant):
        constant_value = node.value
        return lambda _namespace: constant_value

    if isinstance(node, ast.Name):
        var_name = node.id
        if var_name.startswith("_"):
            raise ValueError(f"Unsupported name: {var_name:s}")

        def _EvalName(namespace):
            try:
                return namespace[var_name]
            except KeyError as exception:
                raise NameError(f"name '{var_name:s}' is not defined") from exception

        return _EvalName

    if isinstance(node, ast.Attribute):
        attr_name = node.attr
        if attr_name.startswith("_"):
            raise ValueError(f"Unsupported attribute: {attr_name:s}")
        if isinstance(node.value, ast.Name):
            var_name = node.value.id
            if var_name.startswith("_"):
                raise ValueError(f"Unsupported name: {var_name:s}")

            def _EvalNameAttr(namespace):
                try:
                    value = namespace[var_name]
                except KeyError as exception:
                    raise NameError(
                        f"name '{var_name:s}' is not defined"
                    ) from exception
                return getattr(value, attr_name)

            return _EvalNameAttr

        target_eval = _CompileExpressionNode(node.value)
        return lambda namespace: getattr(target_eval(namespace), attr_name)

    if isinstance(node, ast.UnaryOp):
        unary_operator = _AST_UNARY_OPERATORS.get(type(node.op))
        if unary_operator is None:
            operator_name = type(node.op).__name__
            raise ValueError(f"Unsupported unary operator: {operator_name:s}")
        operand_eval = _CompileExpressionNode(node.operand)
        return lambda namespace: unary_operator(operand_eval(namespace))

    if isinstance(node, ast.BinOp):
        return _CompileBinOp(node)

    if isinstance(node, ast.BoolOp):
        value_evaluators = tuple(
            _CompileExpressionNode(value_node) for value_node in node.values
        )
        if isinstance(node.op, ast.And):

            def _EvalAnd(namespace):
                result = True
                for evaluator in value_evaluators:
                    result = evaluator(namespace)
                    if not result:
                        return result
                return result

            return _EvalAnd

        if isinstance(node.op, ast.Or):

            def _EvalOr(namespace):
                result = False
                for evaluator in value_evaluators:
                    result = evaluator(namespace)
                    if result:
                        return result
                return result

            return _EvalOr

        operator_name = type(node.op).__name__
        raise ValueError(f"Unsupported boolean operator: {operator_name:s}")

    if isinstance(node, ast.Compare):
        return _CompileCompare(node)

    if isinstance(node, ast.IfExp):
        test_eval = _CompileExpressionNode(node.test)
        body_eval = _CompileExpressionNode(node.body)
        orelse_eval = _CompileExpressionNode(node.orelse)
        return lambda namespace: (
            body_eval(namespace) if test_eval(namespace) else orelse_eval(namespace)
        )

    if isinstance(node, ast.Tuple):
        element_evaluators = tuple(
            _CompileExpressionNode(element) for element in node.elts
        )
        return lambda namespace: tuple(
            evaluator(namespace) for evaluator in element_evaluators
        )

    if isinstance(node, ast.List):
        element_evaluators = tuple(
            _CompileExpressionNode(element) for element in node.elts
        )
        return lambda namespace: [
            evaluator(namespace) for evaluator in element_evaluators
        ]

    node_name = type(node).__name__
    raise ValueError(f"Unsupported expression node: {node_name:s}")


def CompileExpression(expression_string):
    """Parses and compiles a restricted Python expression into a safe callable.

    Static validation errors (ValueError) are deferred until evaluation time so
    callers handle them uniformly as MappingError.

    Args:
      expression_string (str): Python expression string.

    Returns:
      callable: evaluator accepting a namespace dict.

    Raises:
      SyntaxError: if expression_string is not valid Python expression syntax.
    """
    expression_ast = ast.parse(expression_string, mode="eval")
    try:
        return _CompileExpressionNode(expression_ast)
    except ValueError as exception:
        error_message = str(exception)

        def _RaiseValidationError(_namespace):
            raise ValueError(error_message)

        return _RaiseValidationError
