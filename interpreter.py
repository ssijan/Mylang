from .scanner import TokenType

class RuntimeError(Exception):
    def __init__(self, message, line=None):
        super().__init__(message)
        self.line = line

class BreakException(Exception): pass
class ContinueException(Exception): pass

class Interpreter:
    def __init__(self):
        self.global_env = {}
        self.environment = self.global_env
        self.errors = []
        self.loop_depth = 0
        self.max_iterations = 10000  

    def interpret(self, statements):
        try:
            for statement in statements:
                self.execute(statement)
            return True
        except RuntimeError as e:
            self.errors.append(f"[line {e.line if e.line else '?'}] Runtime error: {str(e)}")
            return False

    def execute(self, stmt):
        if stmt is None:
            return
                
        stmt_type = stmt[0]
        line = stmt[-1]  

        try:
            if stmt_type == 'print':
                _, value, _ = stmt
                result = self.evaluate(value)
                print(self.stringify(result), end='')
            elif stmt_type == 'println':
                _, value, _ = stmt
                result = self.evaluate(value)
                print(self.stringify(result))
            elif stmt_type == 'expr':
                _, expr, _ = stmt
                self.evaluate(expr)
            elif stmt_type == 'if':
                self.execute_if(stmt)
            elif stmt_type == 'block':
                _, statements, _ = stmt
                self.execute_block(statements)
            elif stmt_type == 'while':
                self.execute_while(stmt)
            elif stmt_type == 'assign':
                _, name, value_expr, _ = stmt
                value = self.evaluate(value_expr)
                self.environment[name] = value
                
            else:
                raise RuntimeError(f"Unknown statement type: {stmt_type}", line)
        except RuntimeError as e:
            raise e
        except Exception as e:
            raise RuntimeError(f"Unexpected error: {str(e)}", line)
        
    def execute_if(self, stmt):
        _, condition, then_branch, else_branch, line = stmt
        if self.is_truthy(self.evaluate(condition)):
            self.execute(then_branch)
        elif else_branch is not None:
            self.execute(else_branch)
            
    def execute_block(self, statements):
        previous_env = self.environment
        try:
            self.environment = {'parent': previous_env}  
            for statement in statements:
                self.execute(statement)
        finally:
            self.environment = previous_env

    def execute_while(self, stmt):
        _, condition, body, line = stmt
        iterations = 0
        self.loop_depth += 1
        
        try:
            while self.is_truthy(self.evaluate(condition)):
                iterations += 1
                if iterations > self.max_iterations:
                    raise RuntimeError("Loop iteration limit exceeded", line)
                
                try:
                    self.execute(body)
                except RuntimeError as e:
                    if "break" in str(e):
                        break
                    elif "continue" in str(e):
                        continue
                    else:
                        raise
        finally:
            self.loop_depth -= 1

    def evaluate(self, expr):
        if expr is None:
            return None

        expr_type = expr[0]
        line = expr[-1]  

        try:
            if expr_type == 'literal':
                _, value, _ = expr
                return value
            elif expr_type == 'var':
                _, name, _ = expr
                return self.lookup_variable(name)
            elif expr_type == 'assign':
                _, name, value_expr, _ = expr
                value = self.evaluate(value_expr)
                self.assign_variable(name, value)
                return value
            elif expr_type == 'binary':
                return self.evaluate_binary(expr)
            elif expr_type == 'unary':
                return self.evaluate_unary(expr)
            elif expr_type == 'group':
                _, expr, _ = expr
                return self.evaluate(expr)
            elif expr_type == 'input':
                _, prompt_expr, line = expr
                prompt = self.evaluate(prompt_expr)
                value = input(prompt)
                try:
                    return float(value) if '.' in value else int(value)
                except ValueError:
                    return value   # Return the string as is
            elif expr_type == 'postfix_unary':
                _, operator, var_expr, _ = expr
                var_name = var_expr[1]  # Assume var_expr is ('var', name, line)
                old_value = self.lookup_variable(var_name)
                
                # Extract operator string (handle both Enum and raw string cases)
                op_str = operator.value if hasattr(operator, 'value') else operator
                
                if op_str == '++':
                    new_value = old_value + 1
                elif op_str == '--':
                    new_value = old_value - 1
                else:
                    raise RuntimeError(f"Unknown postfix operator: {op_str}", line)
                
                self.assign_variable(var_name, new_value)
                return old_value  # Postfix returns OLD value

            elif expr_type == 'prefix_unary':
                _, operator, var_expr, _ = expr
                var_name = var_expr[1]  # Assume var_expr is ('var', name, line)
                old_value = self.lookup_variable(var_name)
                
                # Extract operator string
                op_str = operator.value if hasattr(operator, 'value') else operator
                
                if op_str == '++':
                    new_value = old_value + 1
                elif op_str == '--':
                    new_value = old_value - 1
                else:
                    raise RuntimeError(f"Unknown prefix operator: {op_str}", line)
                
                self.assign_variable(var_name, new_value)
                return new_value  # Prefix returns NEW value
            # --- END OF NEW CASES ---
            else:
                raise RuntimeError(f"Unknown expression type: {expr_type}", line)
        except RuntimeError as e:
            raise e
        except Exception as e:
            raise RuntimeError(f"Evaluation error: {str(e)}", line)

    def lookup_variable(self, name):
        env = self.environment
        while env is not None:
            if name in env:
                return env[name]
            env = env.get('parent', None)
        return None  # Undefined variables return None

    def assign_variable(self, name, value):
        env = self.environment
        while env is not None:
            if name in env:
                env[name] = value
                return
            env = env.get('parent', None)
        # If not found, create in current scope
        self.environment[name] = value

    def evaluate_binary(self, expr):
        _, operator, left_expr, right_expr, line = expr
        left = self.evaluate(left_expr)
        right = self.evaluate(right_expr)

        try:
            if operator == TokenType.PLUS:
                if isinstance(left, str) or isinstance(right, str):
                    return str(left) + str(right)
                return left + right
            elif operator == TokenType.MINUS:
                self.check_number_operands(operator, left, right, line)
                return left - right
            elif operator == TokenType.STAR:
                if isinstance(left, str) and isinstance(right, (int, float)):
                    return left * int(right)
                elif isinstance(left, (int, float)) and isinstance(right, str):
                    return int(left) * right
                self.check_number_operands(operator, left, right, line)
                return left * right
            elif operator == TokenType.SLASH:
                self.check_number_operands(operator, left, right, line)
                if right == 0:
                    raise RuntimeError("Division by zero", line)
                return left / right
            elif operator == TokenType.PERCENT:
                self.check_number_operands(operator, left, right, line)
                return left % right
            elif operator == TokenType.EQUAL_EQUAL:
                return left == right
            elif operator == TokenType.BANG_EQUAL:
                return left != right
            elif operator == TokenType.GREATER:
                self.check_number_operands(operator, left, right, line)
                return left > right
            elif operator == TokenType.GREATER_EQUAL:
                self.check_number_operands(operator, left, right, line)
                return left >= right
            elif operator == TokenType.LESS:
                self.check_number_operands(operator, left, right, line)
                return left < right
            elif operator == TokenType.LESS_EQUAL:
                self.check_number_operands(operator, left, right, line)
                return left <= right
            else:
                raise RuntimeError(f"Unknown binary operator: {operator}", line)
        except TypeError as e:
            raise RuntimeError(f"Type error in operation: {str(e)}", line)

    def evaluate_unary(self, expr):
        _, operator, right_expr, line = expr
        right = self.evaluate(right_expr)

        try:
            if operator == TokenType.MINUS:
                self.check_number_operand(operator, right, line)
                return -right
            elif operator == TokenType.BANG:
                return not self.is_truthy(right)
            else:
                raise RuntimeError(f"Unknown unary operator: {operator}", line)
        except TypeError as e:
            raise RuntimeError(f"Type error in operation: {str(e)}", line)

    def is_truthy(self, value):
        if value is None:
            return False
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return value != 0
        if isinstance(value, str):
            return len(value) > 0
        return True

    def stringify(self, value):
        if value is None:
            return "nil"
        if isinstance(value, bool):
            return str(value).lower()
        if isinstance(value, float):
            if value.is_integer():
                return str(int(value))
            return str(value)
        return str(value)

    def check_number_operand(self, operator, operand, line):
        if isinstance(operand, (int, float)):
            return
        raise RuntimeError(f"Operand must be a number for operator {operator}", line)

    def check_number_operands(self, operator, left, right, line):
        if isinstance(left, (int, float)) and isinstance(right, (int, float)):
            return
        raise RuntimeError(f"Operands must be numbers for operator {operator}", line)