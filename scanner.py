from enum import Enum

class TokenType(Enum):
    # Single-character tokens
    LEFT_PAREN = '('
    RIGHT_PAREN = ')'
    LEFT_BRACE = '{'
    RIGHT_BRACE = '}'
    COMMA = ','
    SEMICOLON = ';'
    
    # Operators
    PLUS = '+'
    MINUS = '-'
    STAR = '*'
    SLASH = '/'
    PERCENT = '%'
    BANG = '!'
    EQUAL = '='
    LESS = '<'
    GREATER = '>'
    
    # Multi-character operators
    PLUS_PLUS = '++'
    MINUS_MINUS = '--'
    BANG_EQUAL = '!='
    EQUAL_EQUAL = '=='
    LESS_EQUAL = '<='
    GREATER_EQUAL = '>='
    
    # Literals
    IDENTIFIER = 'IDENTIFIER'
    NUMBER = 'NUMBER'
    STRING = 'STRING'
    
    # Keywords
    PRINT = 'print'
    PRINTLN = 'println'
    INPUT = 'input'
    IF = 'if'
    ELSE = 'else'
    WHILE = 'while'
    FOR = 'for'
    BREAK = 'break'
    CONTINUE = 'continue'
    AND = 'and'
    OR = 'or'
    NOT = 'not'
    TRUE = 'true'
    FALSE = 'false'
    VAR = 'var' 
    
    EOF = 'EOF'

class Token:
    def __init__(self, type, lexeme, literal, line):
        self.type = type
        self.lexeme = lexeme
        self.literal = literal
        self.line = line
    
    def __str__(self):
        return f"{self.type} {self.lexeme} {self.literal}"

class Scanner:
    keywords = {
        'print': TokenType.PRINT,
        'println': TokenType.PRINTLN,
        'input': TokenType.INPUT,
        'if': TokenType.IF,
        'else': TokenType.ELSE,
        'while': TokenType.WHILE,
        'for': TokenType.FOR,
        'and': TokenType.AND,
        'or': TokenType.OR,
        'not': TokenType.NOT,
        'true': TokenType.TRUE,
        'false': TokenType.FALSE,
    }
    
    def __init__(self, source):
        self.source = source
        self.tokens = []
        self.start = 0
        self.current = 0
        self.line = 1
        self.errors = []
    
    def scan_tokens(self):
        while not self.is_at_end():
            self.start = self.current
            self.scan_token()
        
        self.tokens.append(Token(TokenType.EOF, "", None, self.line))
        return self.tokens, self.errors
    
    def is_at_end(self):
        return self.current >= len(self.source)
    
    def scan_token(self):
        try:
            c = self.advance()
            # Handle single-line comments
            if c == '/' and self.match('/'):
                while self.peek() != '\n' and not self.is_at_end():
                    self.advance()
                return
            
            # Handle multi-line comments (if you want)
            elif c == '/' and self.match('*'):
                while not (self.peek() == '*' and self.peek_next() == '/'):
                    if self.is_at_end():
                        raise RuntimeError("Unterminated comment")
                    self.advance()
                self.advance() 
                self.advance() 
                return
            
            # Single-character tokens
            if c == '(': self.add_token(TokenType.LEFT_PAREN)
            elif c == ')': self.add_token(TokenType.RIGHT_PAREN)
            elif c == '{': self.add_token(TokenType.LEFT_BRACE)
            elif c == '}': self.add_token(TokenType.RIGHT_BRACE)
            elif c == ',': self.add_token(TokenType.COMMA)
            elif c == ';': self.add_token(TokenType.SEMICOLON)
            elif c == '*': self.add_token(TokenType.STAR)
            elif c == '/':
                if self.match('/'):
                    while self.peek() != '\n' and not self.is_at_end():
                        self.advance()
                else:
                    self.add_token(TokenType.SLASH)
            elif c == '%': self.add_token(TokenType.PERCENT)
            
            # Multi-character operators
            elif c == '+':
                self.add_token(TokenType.PLUS_PLUS if self.match('+') else TokenType.PLUS)
            elif c == '-':
                self.add_token(TokenType.MINUS_MINUS if self.match('-') else TokenType.MINUS)
            elif c == '!':
                self.add_token(TokenType.BANG_EQUAL if self.match('=') else TokenType.BANG)
            elif c == '=':
                self.add_token(TokenType.EQUAL_EQUAL if self.match('=') else TokenType.EQUAL)
            elif c == '<':
                self.add_token(TokenType.LESS_EQUAL if self.match('=') else TokenType.LESS)
            elif c == '>':
                self.add_token(TokenType.GREATER_EQUAL if self.match('=') else TokenType.GREATER)
            
            # Whitespace
            elif c in (' ', '\r', '\t'): pass
            elif c == '\n': self.line += 1
            
            # Literals
            elif c == '"': self.string()
            elif c.isdigit(): self.number()
            elif c.isalpha() or c == '_': self.identifier()
            else:
                raise RuntimeError(f"Unexpected character '{c}'")
                
        except RuntimeError as e:
            self.errors.append(f"[line {self.line}] Error: {str(e)}")
            self.synchronize()
    
    def advance(self):
        self.current += 1
        return self.source[self.current - 1]
    
    def add_token(self, type, literal=None):
        text = self.source[self.start:self.current]
        self.tokens.append(Token(type, text, literal, self.line))
    
    def match(self, expected):
        if self.is_at_end(): return False
        if self.source[self.current] != expected: return False
        self.current += 1
        return True
    
    def peek(self):
        return '\0' if self.is_at_end() else self.source[self.current]
    
    def string(self):
        while self.peek() != '"' and not self.is_at_end():
            if self.peek() == '\\':  # Handle escape sequences
                self.advance()
                # Add cases for \n, \t, etc.
            if self.peek() == '\n':
                self.line += 1
            self.advance()
        
        if self.is_at_end():
            raise RuntimeError("Unterminated string")
        
        self.advance()
        value = self.source[self.start + 1:self.current - 1]
        self.add_token(TokenType.STRING, value)
    
    def number(self):
        while self.peek().isdigit(): self.advance()
        
        if self.peek() == '.' and self.peek_next().isdigit():
            self.advance()
            while self.peek().isdigit(): self.advance()
        
        self.add_token(TokenType.NUMBER, float(self.source[self.start:self.current]))
    
    def identifier(self):
        while self.peek().isalnum() or self.peek() == '_': self.advance()
        text = self.source[self.start:self.current]
        token_type = self.keywords.get(text, TokenType.IDENTIFIER)
        self.add_token(token_type)
    
    def peek_next(self):
        return '\0' if self.current + 1 >= len(self.source) else self.source[self.current + 1]
    
    def synchronize(self):
        while not self.is_at_end():
            if self.previous().type == TokenType.SEMICOLON:
                return
            
            if self.peek() in {'{', '}', '(', ')', ',', ';', '+', '-', '*', '/'}:
                return
            
            self.advance()
    
    def previous(self):
        return self.tokens[-1] if self.tokens else None