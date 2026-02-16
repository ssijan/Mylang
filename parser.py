from .scanner import TokenType

class ParseError(Exception):
    def __init__(self, message, line=None):
        super().__init__(message)
        self.line = line

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.current = 0
        self.errors = []
    
    def parse(self):
        statements = []
        while not self.is_at_end():
            try:
                stmt = self.statement()
                if stmt is not None:
                    statements.append(stmt)
            except ParseError as e:
                self.errors.append(f"[line {e.line if e.line else self.peek().line}] {str(e)}")
                self.synchronize()
        
        return statements, self.errors
    
    def statement(self):
        try:
            if self.match(TokenType.PRINT):
                return self.print_statement()
            elif self.match(TokenType.PRINTLN):
                return self.println_statement()
            elif self.match(TokenType.IF):
                return self.if_statement()
            elif self.match(TokenType.WHILE):
                return self.while_statement()
            elif self.match(TokenType.FOR):
                return self.for_statement()
            elif self.match(TokenType.LEFT_BRACE):
                return self.block_statement()
            return self.expression_statement()
        except ParseError as e:
            raise e
        except Exception as e:
            raise ParseError(f"Unexpected error: {str(e)}", self.peek().line)
    
    def print_statement(self):
        line = self.previous().line
        value = self.expression()
        self.consume(TokenType.SEMICOLON, "Expect ';' after value.")
        return ('print', value, line)
    
    def println_statement(self):
        line = self.previous().line
        value = self.expression()
        self.consume(TokenType.SEMICOLON, "Expect ';' after value.")
        return ('println', value, line)
    
    def if_statement(self):
        line = self.previous().line
        condition = self.expression()
        self.consume(TokenType.LEFT_BRACE, "Expect '{' after if condition.")
        then_branch = self.block_statement()
        
        else_branch = None
        if self.match(TokenType.ELSE):
            if self.match(TokenType.LEFT_BRACE):
                else_branch = self.block_statement()
            elif self.match(TokenType.IF):
                else_branch = self.if_statement() 
            else:
                raise ParseError("Expect '{' or 'if' after 'else'", self.peek().line)
        
        return ('if', condition, then_branch, else_branch, line)
    
    def while_statement(self):
        line = self.previous().line
        condition = self.expression()
        self.consume(TokenType.LEFT_BRACE, "Expect '{' after while condition.")
        body = self.block_statement()
        return ('while', condition, body, line)
    
    def for_statement(self):
        line = self.previous().line
        
        initializer = None
        if self.match(TokenType.SEMICOLON):
            pass  
        else:
            if self.match(TokenType.VAR):
                initializer = self.var_declaration()
            else:
                initializer = self.expression()
                self.consume(TokenType.SEMICOLON, "Expect ';' after for loop initializer")
        
        condition = None
        if not self.check(TokenType.SEMICOLON):
            condition = self.expression()
        self.consume(TokenType.SEMICOLON, "Expect ';' after for loop condition")
        
        increment = None
        if not self.check(TokenType.LEFT_BRACE):
            increment = self.expression()
        
        self.consume(TokenType.LEFT_BRACE, "Expect '{' before for loop body")
        body = self.block_statement()
        
        statements = []
        if initializer:
            statements.append(initializer)
        
        if condition is None:
            condition = ('literal', True, line)
        
        if increment:
            body = ('block', [body, ('expr', increment, line)], line)
        
        statements.append(('while', condition, body, line))
        return ('block', statements, line)


    def block_statement(self):
        line = self.previous().line
        statements = []
        while not self.check(TokenType.RIGHT_BRACE) and not self.is_at_end():
            stmt = self.statement()
            if stmt is not None:
                statements.append(stmt)
            
        self.consume(TokenType.RIGHT_BRACE, "Expect '}' after block.")
        return ('block', statements, line)
    
    def expression_statement(self):
        expr = self.expression()

        if not self.check(TokenType.RIGHT_BRACE):
            self.consume(TokenType.SEMICOLON, "Expect ';' after expression.")
        return ('expr', expr, self.previous().line)
    
    def expression(self):
        return self.assignment()
    
    def assignment(self):
        expr = self.equality()
        line = self.peek().line
        
        if self.match(TokenType.EQUAL):
            equals = self.previous()
            value = self.assignment()
            
            if isinstance(expr, tuple) and expr[0] == 'var':
                return ('assign', expr[1], value, line)
            
            raise ParseError("Invalid assignment target", equals.line)
        
        return expr
    
    def equality(self):
        expr = self.comparison()
        line = self.peek().line
        
        while self.match(TokenType.BANG_EQUAL, TokenType.EQUAL_EQUAL):
            operator = self.previous()
            right = self.comparison()
            expr = ('binary', operator.type, expr, right, line)
        
        return expr
    
    def comparison(self):
        expr = self.term()
        line = self.peek().line
        
        while self.match(TokenType.GREATER, TokenType.GREATER_EQUAL, 
                        TokenType.LESS, TokenType.LESS_EQUAL):
            operator = self.previous()
            right = self.term()
            expr = ('binary', operator.type, expr, right, line)
        
        return expr
    
    def term(self):
        # Handle prefix ++ and -- 
        line = self.peek().line
        if self.match(TokenType.PLUS_PLUS, TokenType.MINUS_MINUS):
            operator = self.previous()
            right = self.factor()  
            return ('prefix_unary', operator.type, right, line)

        # Handle normal term (factor followed by binary +/-)
        expr = self.factor()
        line = self.peek().line

        # Handle postfix ++ and -- 
        if self.match(TokenType.PLUS_PLUS, TokenType.MINUS_MINUS):
            operator = self.previous()
            return ('postfix_unary', operator.type, expr, line)

        # Handle binary + and - (original behavior)
        while self.match(TokenType.PLUS, TokenType.MINUS):
            operator = self.previous()
            right = self.factor()
            expr = ('binary', operator.type, expr, right, line)

        return expr
    
    def factor(self):
        expr = self.unary()
        line = self.peek().line
        
        while self.match(TokenType.STAR, TokenType.SLASH, TokenType.PERCENT):
            operator = self.previous()
            right = self.unary()
            expr = ('binary', operator.type, expr, right, line)
        
        return expr
    
    def unary(self):
        if self.match(TokenType.BANG, TokenType.MINUS):
            operator = self.previous()
            right = self.unary()
            return ('unary', operator.type, right, operator.line)
        
        return self.primary()
    
    def primary(self):
        if self.match(TokenType.FALSE):
            return ('literal', False, self.previous().line)
        if self.match(TokenType.TRUE):
            return ('literal', True, self.previous().line)
        if self.match(TokenType.NUMBER, TokenType.STRING):
            return ('literal', self.previous().literal, self.previous().line)
        if self.match(TokenType.IDENTIFIER):
            return ('var', self.previous().lexeme, self.previous().line)
        if self.match(TokenType.LEFT_PAREN):
            expr = self.expression()
            self.consume(TokenType.RIGHT_PAREN, "Expect ')' after expression.")
            return ('group', expr, self.previous().line)

        if self.match(TokenType.INPUT):
            line = self.previous().line
            
            if self.check(TokenType.STRING):
                prompt = self.expression() 
                return ('input', prompt, line)
            else:
            
                return ('input', ('literal', '', line), line)
            
        raise ParseError("Expect expression", self.peek().line)
    
    def var_declaration(self):
        line = self.previous().line
        name = self.consume(TokenType.IDENTIFIER, "Expect variable name.")
        
        initializer = None
        if self.match(TokenType.EQUAL):
            initializer = self.expression()
        
        self.consume(TokenType.SEMICOLON, "Expect ';' after variable declaration.")
        return ('var', name.lexeme, initializer, line)
    
    def match(self, *types):
        for type in types:
            if self.check(type):
                self.advance()
                return True
        return False
    
    def check(self, type):
        if self.is_at_end():
            return False
        return self.peek().type == type
    
    def advance(self):
        if not self.is_at_end():
            self.current += 1
        return self.previous()
    
    def check_next(self, type):
        if self.is_at_end():
            return False
        if self.tokens[self.current + 1].type != type:
            return False
        return True
    
    def previous(self):
        return self.tokens[self.current - 1]
    
    def peek(self):
        return self.tokens[self.current]
    
    def is_at_end(self):
        return self.peek().type == TokenType.EOF
    
    def consume(self, type, message):
        if self.check(type):
            return self.advance()
        raise ParseError(message, self.peek().line)
    
    def synchronize(self):
        self.advance()
        
        while not self.is_at_end():
            if self.previous().type == TokenType.SEMICOLON:
                return
            
            # Only include keywords you actually support
            if self.peek().type in {
                TokenType.FOR, TokenType.IF, TokenType.WHILE,
                TokenType.PRINT, TokenType.VAR, TokenType.RETURN
            }:
                return
            
            self.advance()