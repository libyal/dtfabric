#!/usr/bin/env python3
"""Tests for the restricted Python expression compiler."""

import ast
import types
import unittest

from dtfabric.runtime import expressions

from tests import test_lib


class CompileExpressionTest(test_lib.BaseTestCase):
    """Restricted expression compiler tests."""

    def testAllowedExpressions(self):
        """Tests evaluating supported expression constructs."""
        namespace = {
            "a": 6,
            "b": 3,
            "obj": types.SimpleNamespace(
                inner=types.SimpleNamespace(size=10), flags=0x8001
            ),
        }

        cases = (
            ("42", 42),
            ("a + b", 9),
            ("10 - a", 4),
            ("a - b", 3),
            ("a * b", 18),
            ("a / b", 2.0),
            ("a // b", 2),
            ("a % 4", 2),
            ("a << 2", 24),
            ("a >> 1", 3),
            ("a & b", 2),
            ("a | b", 7),
            ("a ^ b", 5),
            ("-a", -6),
            ("+a", 6),
            ("~a", -7),
            ("not 0", True),
            ("a == 6 and b == 3", True),
            ("a == 0 and b == 3", False),
            ("a == 0 or b == 3", True),
            ("a == 0 or b == 0", False),
            ("0 < b < a < 10", True),
            ("0 < a < b < 10", False),
            ("b in (1, 3, 5)", True),
            ("b not in [1, 2]", True),
            ("a if a > b else b", 6),
            ("a if a < b else b", 3),
            ("obj.flags & 0x8000 != 0", True),
            ("obj.inner.size", 10),
        )

        for expr, expected in cases:
            evaluator = expressions.CompileExpression(expr)
            self.assertEqual(evaluator(namespace), expected, expr)

    def testShortCircuitBoolOp(self):
        """Tests that boolean and/or short-circuit without evaluating later terms."""
        self.assertFalse(expressions.CompileExpression("False and missing_var")({}))
        self.assertTrue(expressions.CompileExpression("True or missing_var")({}))

    def testRejectedExpressions(self):
        """Tests that unsafe or unsupported syntax is rejected."""
        with self.assertRaises(SyntaxError):
            expressions.CompileExpression("a +")

        namespace = {"a": 2, "obj": types.SimpleNamespace(x=1)}

        for blocked in (
            "len([1, 2])",
            "obj.__class__",
            "_secret",
            "_secret.x",
            "a ** 10",
            "[1, 2][0]",
            "1 << -1",
            "1 << 129",
            "1 >> -1",
            "1 >> 129",
            "'a' * 100",
            "5 * 'a'",
            "True * 5",
            "a is b",
            "0 < a is b",
            "(x for x in [1])",
        ):
            evaluator = expressions.CompileExpression(blocked)
            with self.assertRaises(ValueError, msg=blocked):
                evaluator(namespace)

        with self.assertRaises(NameError):
            expressions.CompileExpression("missing_var")(namespace)

        with self.assertRaises(NameError):
            expressions.CompileExpression("missing_obj.x")(namespace)

        # Defensive guards for AST operator nodes not produced by standard syntax.
        # pylint: disable=protected-access
        with self.assertRaises(ValueError):
            expressions._CompileExpressionNode(
                ast.UnaryOp(op=ast.AST(), operand=ast.Constant(1))
            )
        with self.assertRaises(ValueError):
            expressions._CompileExpressionNode(
                ast.BoolOp(op=ast.AST(), values=[ast.Constant(1), ast.Constant(2)])
            )


if __name__ == "__main__":
    unittest.main()
