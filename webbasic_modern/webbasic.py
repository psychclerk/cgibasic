#!/usr/bin/env python3
"""
WebBasic Modern Interpreter v2.0
A modernized WebBasic interpreter for dynamic web apps with SQLite/MySQL support.

Features:
- CGI integration with automatic form/query variable creation
- Template engine with {{ }} syntax
- SQLite and MySQL database support with prepared statements
- Session management
- Security features (XSS protection, CSRF, input validation)
- Modern control structures (TRY/CATCH, FOREACH)
- JSON support
- HTTP client
"""

import os
import sys
import re
import cgi
import cgitb
import sqlite3
import hashlib
import json
import urllib.parse
import urllib.request
import smtplib
from email.mime.text import MIMEText
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union, Callable, ClassVar
from dataclasses import dataclass, field
import secrets
import bcrypt

# Enable CGI traceback for debugging
cgitb.enable()

# ============================================================================
# CONFIGURATION
# ============================================================================

@dataclass
class Config:
    """Configuration settings loaded from webbasics.ini or environment."""
    script_dir: str = "/var/www/webbasic"
    upload_dir: str = "/tmp/uploads"
    max_upload_size: int = 10 * 1024 * 1024  # 10MB
    session_timeout: int = 3600  # 1 hour
    db_sqlite_path: str = "/var/www/data/app.db"
    db_mysql_host: str = "localhost"
    db_mysql_user: str = "root"
    db_mysql_pass: str = ""
    db_mysql_name: str = "webbasic"
    smtp_host: str = "localhost"
    smtp_port: int = 25
    smtp_user: str = ""
    smtp_pass: str = ""
    debug: bool = True
    csrf_enabled: bool = True
    xss_protection: bool = True
    
    @classmethod
    def load(cls, ini_path: str = "webbasics.ini") -> 'Config':
        """Load configuration from INI file."""
        config = cls()
        if os.path.exists(ini_path):
            try:
                with open(ini_path, 'r') as f:
                    for line in f:
                        line = line.strip()
                        if not line or line.startswith(';') or line.startswith('#'):
                            continue
                        if '=' in line:
                            key, value = line.split('=', 1)
                            key = key.strip().lower()
                            value = value.strip()
                            
                            if hasattr(config, key):
                                attr_type = type(getattr(config, key))
                                if attr_type == bool:
                                    value = value.lower() in ('true', '1', 'yes', 'on')
                                elif attr_type == int:
                                    value = int(value)
                                setattr(config, key, value)
            except Exception as e:
                if config.debug:
                    print(f"<!-- Config load error: {e} -->", file=sys.stderr)
        return config

# Global configuration
CONFIG = Config.load()

# ============================================================================
# SESSION MANAGEMENT
# ============================================================================

@dataclass
class Session:
    """Session management with flash messages."""
    id: str
    data: Dict[str, Any] = field(default_factory=dict)
    created: datetime = field(default_factory=datetime.now)
    flash: Dict[str, Any] = field(default_factory=dict)
    
    _sessions: ClassVar[Dict[str, 'Session']] = {}
    
    @classmethod
    def get_current(cls) -> Optional['Session']:
        """Get current session from cookie or create new one."""
        cookie = os.environ.get('HTTP_COOKIE', '')
        session_id = None
        
        if cookie:
            for item in cookie.split(';'):
                if '=' in item:
                    key, value = item.split('=', 1)
                    if key.strip() == 'WBSID':
                        session_id = value.strip()
                        break
        
        if session_id and session_id in cls._sessions:
            session = cls._sessions[session_id]
            # Check timeout
            if (datetime.now() - session.created).total_seconds() < CONFIG.session_timeout:
                return session
            else:
                del cls._sessions[session_id]
        
        # Create new session
        session_id = secrets.token_urlsafe(32)
        session = cls(id=session_id)
        cls._sessions[session_id] = session
        return session
    
    def save(self):
        """Save session and send cookie."""
        print(f"Set-Cookie: WBSID={self.id}; Path=/; HttpOnly; SameSite=Strict")
    
    def set_flash(self, key: str, value: Any):
        """Set a flash message."""
        self.flash[key] = value
    
    def get_flash(self, key: str, default: Any = None) -> Any:
        """Get and remove a flash message."""
        return self.flash.pop(key, default)
    
    def destroy(self):
        """Destroy the session."""
        if self.id in self._sessions:
            del self._sessions[self.id]
        print("Set-Cookie: WBSID=; Path=/; Max-Age=0; HttpOnly")

# ============================================================================
# SECURITY UTILITIES
# ============================================================================

class Security:
    """Security utilities for XSS, CSRF, input validation."""
    
    @staticmethod
    def escape_html(text: str) -> str:
        """Escape HTML special characters to prevent XSS."""
        if not CONFIG.xss_protection:
            return text
        html_escape_table = {
            "&": "&amp;",
            '"': "&quot;",
            "'": "&#x27;",
            ">": "&gt;",
            "<": "&lt;",
        }
        return "".join(html_escape_table.get(c, c) for c in str(text))
    
    @staticmethod
    def generate_csrf_token() -> str:
        """Generate a CSRF token."""
        return secrets.token_urlsafe(32)
    
    @staticmethod
    def validate_csrf_token(token: str, session: Session) -> bool:
        """Validate a CSRF token."""
        if not CONFIG.csrf_enabled:
            return True
        return session.data.get('_csrf_token') == token
    
    @staticmethod
    def hash_password(password: str, rounds: int = 12) -> str:
        """Hash a password using bcrypt."""
        return bcrypt.hashpw(password.encode('utf-8'), 
                           bcrypt.gensalt(rounds)).decode('utf-8')
    
    @staticmethod
    def verify_password(password: str, hashed: str) -> bool:
        """Verify a password against a hash."""
        try:
            return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
        except:
            return False
    
    @staticmethod
    def validate_input(value: str, rules: Dict[str, Any]) -> tuple[bool, str]:
        """
        Validate input against rules.
        Rules: {'required': True, 'type': 'email|int|float', 'min_length': N, 
                'max_length': N, 'pattern': regex}
        """
        if rules.get('required') and not value:
            return False, "Field is required"
        
        if not value:
            return True, ""
        
        if 'type' in rules:
            if rules['type'] == 'email':
                if not re.match(r'^[^@]+@[^@]+\.[^@]+$', value):
                    return False, "Invalid email format"
            elif rules['type'] == 'int':
                if not re.match(r'^-?\d+$', value):
                    return False, "Must be an integer"
            elif rules['type'] == 'float':
                if not re.match(r'^-?\d+(\.\d+)?$', value):
                    return False, "Must be a number"
        
        if 'min_length' in rules and len(value) < rules['min_length']:
            return False, f"Minimum length is {rules['min_length']}"
        
        if 'max_length' in rules and len(value) > rules['max_length']:
            return False, f"Maximum length is {rules['max_length']}"
        
        if 'pattern' in rules:
            if not re.match(rules['pattern'], value):
                return False, "Invalid format"
        
        return True, ""

# ============================================================================
# DATABASE CONNECTIONS
# ============================================================================

class Database:
    """Database connection manager for SQLite and MySQL."""
    
    _connections: Dict[str, Any] = {}
    
    @classmethod
    def connect_sqlite(cls, path: str = None) -> sqlite3.Connection:
        """Connect to SQLite database."""
        path = path or CONFIG.db_sqlite_path
        if 'sqlite' not in cls._connections:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            conn = sqlite3.connect(path, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            cls._connections['sqlite'] = conn
        return cls._connections['sqlite']
    
    @classmethod
    def connect_mysql(cls, host=None, user=None, passwd=None, db=None):
        """Connect to MySQL database (requires mysql-connector-python)."""
        try:
            import mysql.connector
        except ImportError:
            raise ImportError("mysql-connector-python required for MySQL support")
        
        key = 'mysql'
        if key not in cls._connections:
            conn = mysql.connector.connect(
                host=host or CONFIG.db_mysql_host,
                user=user or CONFIG.db_mysql_user,
                password=passwd or CONFIG.db_mysql_pass,
                database=db or CONFIG.db_mysql_name
            )
            cls._connections[key] = conn
        return cls._connections[key]
    
    @classmethod
    def close_all(cls):
        """Close all database connections."""
        for conn in cls._connections.values():
            try:
                conn.close()
            except:
                pass
        cls._connections.clear()

# ============================================================================
# QUERY BUILDER
# ============================================================================

class QueryBuilder:
    """Fluent query builder for SQL operations."""
    
    def __init__(self, db_type: str = 'sqlite', table: str = ''):
        self.db_type = db_type
        self.table = table
        self.columns = ['*']
        self.where_clauses = []
        self.order_by_clauses = []
        self.limit_value = None
        self.offset_value = None
        self.params = []
        self.insert_data = {}
        self.update_data = {}
        self.operation = 'SELECT'
    
    def select(self, *columns) -> 'QueryBuilder':
        """Specify columns to select."""
        self.operation = 'SELECT'
        self.columns = list(columns) if columns else ['*']
        return self
    
    def from_table(self, table: str) -> 'QueryBuilder':
        """Specify table name."""
        self.table = table
        return self
    
    def where(self, condition: str, *params) -> 'QueryBuilder':
        """Add WHERE clause."""
        self.where_clauses.append(condition)
        self.params.extend(params)
        return self
    
    def order_by(self, column: str, direction: str = 'ASC') -> 'QueryBuilder':
        """Add ORDER BY clause."""
        self.order_by_clauses.append(f"{column} {direction.upper()}")
        return self
    
    def limit(self, limit: int, offset: int = 0) -> 'QueryBuilder':
        """Add LIMIT clause."""
        self.limit_value = limit
        self.offset_value = offset
        return self
    
    def insert(self, **data) -> 'QueryBuilder':
        """Prepare INSERT statement."""
        self.operation = 'INSERT'
        self.insert_data = data
        return self
    
    def update(self, **data) -> 'QueryBuilder':
        """Prepare UPDATE statement."""
        self.operation = 'UPDATE'
        self.update_data = data
        return self
    
    def delete(self) -> 'QueryBuilder':
        """Prepare DELETE statement."""
        self.operation = 'DELETE'
        return self
    
    def build(self) -> tuple[str, list]:
        """Build the SQL query and return (sql, params)."""
        if self.operation == 'SELECT':
            sql = f"SELECT {', '.join(self.columns)} FROM {self.table}"
            if self.where_clauses:
                sql += " WHERE " + " AND ".join(self.where_clauses)
            if self.order_by_clauses:
                sql += " ORDER BY " + ", ".join(self.order_by_clauses)
            if self.limit_value is not None:
                sql += f" LIMIT {self.limit_value}"
                if self.offset_value:
                    sql += f" OFFSET {self.offset_value}"
            return sql, self.params
        
        elif self.operation == 'INSERT':
            columns = ', '.join(self.insert_data.keys())
            placeholders = ', '.join(['?' if self.db_type == 'sqlite' else '%s'] 
                                   * len(self.insert_data))
            sql = f"INSERT INTO {self.table} ({columns}) VALUES ({placeholders})"
            return sql, list(self.insert_data.values())
        
        elif self.operation == 'UPDATE':
            set_clauses = [f"{k} = {'?' if self.db_type == 'sqlite' else '%s'}" 
                         for k in self.update_data.keys()]
            sql = f"UPDATE {self.table} SET {', '.join(set_clauses)}"
            params = list(self.update_data.values())
            if self.where_clauses:
                sql += " WHERE " + " AND ".join(self.where_clauses)
                params.extend(self.params)
            return sql, params
        
        elif self.operation == 'DELETE':
            sql = f"DELETE FROM {self.table}"
            if self.where_clauses:
                sql += " WHERE " + " AND ".join(self.where_clauses)
            return sql, self.params
        
        return '', []
    
    def execute(self, conn=None) -> Any:
        """Execute the query and return results."""
        if conn is None:
            conn = Database.connect_sqlite()
        
        sql, params = self.build()
        cursor = conn.cursor()
        
        try:
            cursor.execute(sql, params)
            
            if self.operation == 'SELECT':
                rows = cursor.fetchall()
                return [dict(row) if hasattr(row, 'keys') else dict(zip([d[0] for d in cursor.description], row)) 
                       for row in rows]
            else:
                conn.commit()
                if self.operation == 'INSERT':
                    return cursor.lastrowid
                return cursor.rowcount
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()

# ============================================================================
# TEMPLATE ENGINE
# ============================================================================

class Template:
    """Simple template engine with {{ }} syntax."""
    
    def __init__(self, template_str: str = '', template_file: str = ''):
        self.template = template_str
        if template_file and os.path.exists(template_file):
            with open(template_file, 'r') as f:
                self.template = f.read()
    
    def render(self, context: Dict[str, Any] = None, auto_escape: bool = True) -> str:
        """Render the template with the given context."""
        context = context or {}
        
        def replace_var(match):
            var_expr = match.group(1).strip()
            
            # Handle filters (e.g., {{ name|escape }})
            parts = var_expr.split('|')
            var_name = parts[0].strip()
            filters = parts[1:] if len(parts) > 1 else []
            
            # Get value from context
            value = context.get(var_name, '')
            
            # Apply filters
            for f in filters:
                f = f.strip()
                if f == 'escape' or f == 'e':
                    value = Security.escape_html(str(value))
                elif f == 'raw':
                    auto_escape_local = False
                elif f == 'upper':
                    value = str(value).upper()
                elif f == 'lower':
                    value = str(value).lower()
                elif f == 'json':
                    value = json.dumps(value)
            
            # Auto-escape if enabled and no raw filter
            if auto_escape and 'raw' not in filters:
                value = Security.escape_html(str(value))
            
            return str(value)
        
        # Replace {{ variables }}
        result = re.sub(r'\{\{\s*(.*?)\s*\}\}', replace_var, self.template)
        
        # Handle basic control structures
        # {% if condition %} ... {% endif %}
        def process_if(match):
            condition = match.group(1).strip()
            content = match.group(2)
            else_content = ''
            
            # Check for else
            if '{% else %}' in content:
                parts = content.split('{% else %}')
                content = parts[0]
                else_content = parts[1]
            
            # Evaluate condition (simple evaluation)
            try:
                # Safe evaluation of simple conditions
                cond_result = eval(condition, {"__builtins__": {}}, context)
                if cond_result:
                    return self.render_string(content, context, auto_escape)
                else:
                    return self.render_string(else_content, context, auto_escape)
            except:
                return ''
        
        result = re.sub(r'\{%\s*if\s+(.*?)\s*%\}(.*?)\{%\s*endif\s*%\}', 
                       process_if, result, flags=re.DOTALL)
        
        # {% for item in items %} ... {% endfor %}
        def process_for(match):
            loop_expr = match.group(1).strip()
            content = match.group(2)
            
            # Parse "item in items"
            match_loop = re.match(r'(\w+)\s+in\s+(\w+)', loop_expr)
            if match_loop:
                item_var = match_loop.group(1)
                items_var = match_loop.group(2)
                items = context.get(items_var, [])
                
                output = []
                for item in items:
                    loop_context = context.copy()
                    loop_context[item_var] = item
                    output.append(self.render_string(content, loop_context, auto_escape))
                return ''.join(output)
            return ''
        
        result = re.sub(r'\{%\s*for\s+(.*?)\s*%\}(.*?)\{%\s*endfor\s*%\}', 
                       process_for, result, flags=re.DOTALL)
        
        return result
    
    def render_string(self, template_str: str, context: Dict[str, Any], 
                     auto_escape: bool = True) -> str:
        """Render a template string."""
        temp = Template(template_str)
        return temp.render(context, auto_escape)

# ============================================================================
# HTTP CLIENT
# ============================================================================

class HTTP:
    """HTTP client for making requests."""
    
    @staticmethod
    def get(url: str, headers: Dict[str, str] = None) -> Dict[str, Any]:
        """Make a GET request."""
        headers = headers or {}
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                return {
                    'status': response.status,
                    'headers': dict(response.headers),
                    'body': response.read().decode('utf-8')
                }
        except Exception as e:
            return {'status': 0, 'error': str(e), 'body': ''}
    
    @staticmethod
    def post(url: str, data: Dict[str, Any] = None, 
             headers: Dict[str, str] = None) -> Dict[str, Any]:
        """Make a POST request."""
        headers = headers or {}
        if data:
            if 'Content-Type' not in headers:
                headers['Content-Type'] = 'application/x-www-form-urlencoded'
            data = urllib.parse.urlencode(data).encode('utf-8')
        req = urllib.request.Request(url, data=data, headers=headers, method='POST')
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                return {
                    'status': response.status,
                    'headers': dict(response.headers),
                    'body': response.read().decode('utf-8')
                }
        except Exception as e:
            return {'status': 0, 'error': str(e), 'body': ''}
    
    @staticmethod
    def json_get(url: str, headers: Dict[str, str] = None) -> Any:
        """Make a GET request and parse JSON response."""
        headers = headers or {}
        headers['Accept'] = 'application/json'
        response = HTTP.get(url, headers)
        if response['status'] == 200:
            try:
                return json.loads(response['body'])
            except:
                return None
        return None
    
    @staticmethod
    def json_post(url: str, data: Dict[str, Any] = None, 
                  headers: Dict[str, str] = None) -> Any:
        """Make a POST request with JSON and parse JSON response."""
        headers = headers or {}
        headers['Content-Type'] = 'application/json'
        response = HTTP.post(url, data=json.dumps(data) if data else None, headers=headers)
        if response['status'] == 200:
            try:
                return json.loads(response['body'])
            except:
                return None
        return None

# ============================================================================
# WEBBASIC INTERPRETER
# ============================================================================

class WebBasicInterpreter:
    """Main WebBasic interpreter class."""
    
    def __init__(self):
        self.variables: Dict[str, Any] = {}
        self.arrays: Dict[str, List[Any]] = {}
        self.functions: Dict[str, Callable] = {}
        self.labels: Dict[str, int] = {}
        self.lines: List[str] = []
        self.current_line = 0
        self.output = []
        self.session = None
        self.request_data: Dict[str, Any] = {}
        self.files: List[Dict[str, Any]] = []
        self.in_try_block = False
        self.try_stack = []
    
    def initialize_cgi(self):
        """Initialize CGI environment and populate variables."""
        # Store CGI environment variables
        self.variables['REQUEST_METHOD'] = os.environ.get('REQUEST_METHOD', 'GET')
        self.variables['QUERY_STRING'] = os.environ.get('QUERY_STRING', '')
        self.variables['CONTENT_TYPE'] = os.environ.get('CONTENT_TYPE', '')
        self.variables['CONTENT_LENGTH'] = os.environ.get('CONTENT_LENGTH', '0')
        self.variables['SCRIPT_NAME'] = os.environ.get('SCRIPT_NAME', '')
        self.variables['SERVER_NAME'] = os.environ.get('SERVER_NAME', 'localhost')
        
        # Parse form data and query string
        self.request_data = {}
        
        # Get query string parameters
        if self.variables['QUERY_STRING']:
            query_params = urllib.parse.parse_qs(self.variables['QUERY_STRING'])
            for key, values in query_params.items():
                self.request_data[key] = values[0] if len(values) == 1 else values
                # Also create as variable
                self.variables[key] = self.request_data[key]
        
        # Parse POST data
        if self.variables['REQUEST_METHOD'] == 'POST':
            try:
                form = cgi.FieldStorage()
                for key in form.keys():
                    item = form[key]
                    if isinstance(item, list):
                        self.request_data[key] = [f.value for f in item]
                    elif item.filename:
                        # File upload
                        file_data = {
                            'name': item.filename,
                            'content': item.file.read(),
                            'type': item.type
                        }
                        self.files.append(file_data)
                        self.request_data[key] = file_data
                    else:
                        self.request_data[key] = item.value
                    
                    # Create as variable
                    self.variables[key] = self.request_data[key]
            except Exception as e:
                if CONFIG.debug:
                    print(f"<!-- Form parsing error: {e} -->", file=sys.stderr)
        
        # Initialize session
        self.session = Session.get_current()
        if self.session:
            self.variables['SESSION_ID'] = self.session.id
    
    def run(self, source: str):
        """Run WebBasic source code."""
        self.lines = source.split('\n')
        self.current_line = 0
        
        # First pass: collect labels and functions
        self._first_pass()
        
        # Second pass: execute
        while self.current_line < len(self.lines):
            try:
                self._execute_line()
            except Exception as e:
                if self.in_try_block:
                    self.variables['ERROR'] = str(e)
                    self._handle_exception()
                else:
                    raise e
        
        # Output result
        self._flush_output()
    
    def _first_pass(self):
        """First pass to collect labels and function definitions."""
        for i, line in enumerate(self.lines):
            line = line.strip()
            if not line or line.startswith("'") or line.startswith('REM '):
                continue
            
            # Collect labels (e.g., LABEL_NAME:)
            if ':' in line and not line.startswith('IF') and not line.startswith('SELECT'):
                parts = line.split(':', 1)
                if re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', parts[0]):
                    self.labels[parts[0]] = i
    
    def _execute_line(self):
        """Execute a single line of WebBasic code."""
        line = self.lines[self.current_line].strip()
        self.current_line += 1
        
        if not line or line.startswith("'") or line.startswith('REM '):
            return
        
        # Handle line numbers (optional)
        if re.match(r'^\d+\s+', line):
            line = re.sub(r'^\d+\s+', '', line)
        
        # Parse and execute command
        self._parse_and_execute(line)
    
    def _parse_and_execute(self, line: str):
        """Parse and execute a WebBasic command."""
        line_upper = line.upper()
        
        # Variable assignment
        if '=' in line and not any(line_upper.startswith(cmd) for cmd in 
                                   ['IF', 'WHILE', 'FOR', 'DO', 'SELECT', 'FUNCTION', 'SUB']):
            self._execute_assignment(line)
            return
        
        # Commands
        if line_upper.startswith('PRINT ') or line_upper.startswith('! '):
            self._execute_print(line)
        elif line_upper.startswith('ECHO '):
            self._execute_echo(line)
        elif line_upper.startswith('IF '):
            self._execute_if(line)
        elif line_upper.startswith('ENDIF') or line_upper.startswith('END IF'):
            pass  # Handled by IF
        elif line_upper.startswith('FOR '):
            self._execute_for(line)
        elif line_upper.startswith('NEXT'):
            pass  # Handled by FOR
        elif line_upper.startswith('WHILE '):
            self._execute_while(line)
        elif line_upper.startswith('WEND'):
            pass  # Handled by WHILE
        elif line_upper.startswith('DO '):
            self._execute_do(line)
        elif line_upper.startswith('LOOP'):
            pass  # Handled by DO
        elif line_upper.startswith('GOTO '):
            self._execute_goto(line)
        elif line_upper.startswith('GOSUB '):
            self._execute_gosub(line)
        elif line_upper.startswith('RETURN'):
            self._execute_return()
        elif line_upper.startswith('FUNCTION '):
            self._skip_block('FUNCTION', 'END FUNCTION')
        elif line_upper.startswith('SUB '):
            self._skip_block('SUB', 'END SUB')
        elif line_upper.startswith('TRY'):
            self._execute_try()
        elif line_upper.startswith('CATCH'):
            self._execute_catch()
        elif line_upper.startswith('FINALLY'):
            self._execute_finally()
        elif line_upper.startswith('END TRY'):
            pass
        elif line_upper.startswith('DIM '):
            self._execute_dim(line)
        elif line_upper.startswith('FOREACH '):
            self._execute_foreach(line)
        elif line_upper.startswith('SELECT '):
            self._execute_select(line)
        elif line_upper.startswith('CASE '):
            pass  # Handled by SELECT
        elif line_upper.startswith('END SELECT'):
            pass
        elif line_upper.startswith('EXIT'):
            self._execute_exit(line)
        elif line_upper.startswith('DB.'):
            self._execute_db_command(line)
        elif line_upper.startswith('HTTP.'):
            self._execute_http_command(line)
        elif line_upper.startswith('SESSION.'):
            self._execute_session_command(line)
        elif line_upper.startswith('TEMPLATE.'):
            self._execute_template_command(line)
        elif line_upper.startswith('JSON.'):
            self._execute_json_command(line)
        elif line_upper.startswith('FILE.'):
            self._execute_file_command(line)
        elif line_upper.startswith('SENDMAIL'):
            self._execute_sendmail(line)
        elif line_upper.startswith('VALIDATE.'):
            self._execute_validate_command(line)
        elif line_upper.startswith('REDIRECT '):
            self._execute_redirect(line)
        elif line_upper.startswith('HEADER '):
            self._execute_header(line)
        else:
            # Try to evaluate as expression
            try:
                result = self._evaluate_expression(line)
                if result is not None:
                    self.output.append(str(result))
            except:
                pass
    
    def _execute_assignment(self, line: str):
        """Execute variable assignment."""
        if '=' not in line:
            return
        
        parts = line.split('=', 1)
        var_name = parts[0].strip()
        expr = parts[1].strip()
        
        # Handle array assignment
        if '(' in var_name and ')' in var_name:
            arr_match = re.match(r'(\w+)\((\d+)\)', var_name)
            if arr_match:
                arr_name = arr_match.group(1)
                index = int(arr_match.group(2))
                value = self._evaluate_expression(expr)
                if arr_name not in self.arrays:
                    self.arrays[arr_name] = []
                while len(self.arrays[arr_name]) <= index:
                    self.arrays[arr_name].append(None)
                self.arrays[arr_name][index] = value
                return
        
        # Handle multiple assignment
        if ',' in var_name:
            var_names = [v.strip() for v in var_name.split(',')]
            values = self._evaluate_expression(expr)
            if isinstance(values, (list, tuple)) and len(values) == len(var_names):
                for i, name in enumerate(var_names):
                    self.variables[name] = values[i]
            return
        
        # Simple assignment
        value = self._evaluate_expression(expr)
        self.variables[var_name] = value
    
    def _execute_print(self, line: str):
        """Execute PRINT command."""
        content = line[6:].strip() if line.upper().startswith('PRINT ') else line[2:].strip()
        
        # Handle multiple items separated by commas or semicolons
        parts = re.split(r'[,;]', content)
        output_parts = []
        
        for part in parts:
            part = part.strip()
            if part.startswith('"') or part.startswith("'"):
                # String literal
                output_parts.append(part.strip('"\''))
            else:
                # Expression
                try:
                    value = self._evaluate_expression(part)
                    output_parts.append(str(value))
                except:
                    output_parts.append(part)
        
        self.output.append(''.join(output_parts))
    
    def _execute_echo(self, line: str):
        """Execute ECHO command (literal output)."""
        content = line[5:].strip()
        # Remove quotes if present
        if (content.startswith('"') and content.endswith('"')) or \
           (content.startswith("'") and content.endswith("'")):
            content = content[1:-1]
        self.output.append(content)
    
    def _execute_if(self, line: str):
        """Execute IF statement."""
        # Parse IF condition THEN
        match = re.match(r'IF\s+(.+?)\s+THEN\s*(.*)', line, re.IGNORECASE)
        if not match:
            return
        
        condition = match.group(1)
        then_part = match.group(2).strip()
        
        try:
            cond_result = self._evaluate_expression(condition)
        except:
            cond_result = False
        
        if cond_result:
            if then_part:
                # Single-line IF
                self._parse_and_execute(then_part)
            # Else multi-line IF will be handled by subsequent lines
        else:
            # Skip to ELSE or ENDIF
            self._skip_to_else_or_endif()
    
    def _skip_to_else_or_endif(self):
        """Skip to ELSE or ENDIF block."""
        depth = 1
        while self.current_line < len(self.lines):
            line = self.lines[self.current_line].strip().upper()
            if line.startswith('IF '):
                depth += 1
            elif line.startswith('ENDIF') or line.startswith('END IF'):
                depth -= 1
                if depth == 0:
                    self.current_line += 1
                    return
            elif line.startswith('ELSE') and depth == 1:
                self.current_line += 1
                return
            self.current_line += 1
    
    def _execute_for(self, line: str):
        """Execute FOR loop."""
        match = re.match(r'FOR\s+(\w+)\s*=\s*(\d+)\s+TO\s+(\d+)(?:\s+STEP\s+(\d+))?', 
                        line, re.IGNORECASE)
        if not match:
            return
        
        var_name = match.group(1)
        start = int(match.group(2))
        end = int(match.group(3))
        step = int(match.group(4)) if match.group(4) else 1
        
        # Store loop info
        loop_start = self.current_line
        loop_info = {
            'var': var_name,
            'start': start,
            'end': end,
            'step': step,
            'current': start,
            'start_line': loop_start
        }
        
        # Find NEXT line
        next_line = self._find_next_line('NEXT')
        
        # Execute loop
        while (step > 0 and loop_info['current'] <= end) or \
              (step < 0 and loop_info['current'] >= end):
            self.variables[var_name] = loop_info['current']
            
            # Execute loop body
            temp_line = self.current_line
            while self.current_line < next_line:
                self._execute_line()
            
            loop_info['current'] += step
            self.current_line = loop_start
        
        self.current_line = next_line + 1
    
    def _find_next_line(self, keyword: str) -> int:
        """Find the line number of a matching END/NEXT keyword."""
        depth = 1
        start = self.current_line
        while start < len(self.lines):
            line = self.lines[start].strip().upper()
            if line.startswith(keyword):
                depth -= 1
                if depth == 0:
                    return start
            # Check for nested structures
            if line.startswith('FOR ') or line.startswith('WHILE ') or line.startswith('DO '):
                depth += 1
            elif line.startswith('IF '):
                depth += 1
            start += 1
        return len(self.lines) - 1
    
    def _execute_while(self, line: str):
        """Execute WHILE loop."""
        condition = line[6:].strip()
        loop_start = self.current_line
        
        while True:
            try:
                cond_result = self._evaluate_expression(condition)
            except:
                cond_result = False
            
            if not cond_result:
                break
            
            # Execute loop body
            wend_line = self._find_next_line('WEND')
            temp_line = self.current_line
            while self.current_line <= wend_line:
                self._execute_line()
            
            self.current_line = loop_start
        
        wend_line = self._find_next_line('WEND')
        self.current_line = wend_line + 1
    
    def _execute_do(self, line: str):
        """Execute DO loop."""
        loop_start = self.current_line
        condition = None
        check_at_end = True
        
        # Check for DO WHILE/UNTIL
        if line.upper().startswith('DO WHILE '):
            condition = line[9:].strip()
            check_at_end = False
        elif line.upper().startswith('DO UNTIL '):
            condition = line[9:].strip()
            check_at_end = False
        
        while True:
            if not check_at_end and condition:
                try:
                    cond_result = self._evaluate_expression(condition)
                    if not cond_result:
                        break
                except:
                    break
            
            # Execute loop body
            loop_line = self._find_next_line('LOOP')
            while self.current_line <= loop_line:
                self._execute_line()
            
            if check_at_end and condition:
                try:
                    cond_result = self._evaluate_expression(condition)
                    # DO...LOOP WHILE continues if true
                    # DO...LOOP UNTIL continues if false
                    if 'WHILE' in self.lines[loop_line].upper():
                        if not cond_result:
                            break
                    elif 'UNTIL' in self.lines[loop_line].upper():
                        if cond_result:
                            break
                except:
                    break
            
            self.current_line = loop_start
        
        loop_line = self._find_next_line('LOOP')
        self.current_line = loop_line + 1
    
    def _execute_goto(self, line: str):
        """Execute GOTO statement."""
        label = line[5:].strip()
        if label in self.labels:
            self.current_line = self.labels[label]
        else:
            # Try as line number
            try:
                self.current_line = int(label)
            except:
                pass
    
    def _execute_gosub(self, line: str):
        """Execute GOSUB statement."""
        label = line[6:].strip()
        # Push return address
        if 'return_stack' not in self.variables:
            self.variables['return_stack'] = []
        self.variables['return_stack'].append(self.current_line)
        
        if label in self.labels:
            self.current_line = self.labels[label]
    
    def _execute_return(self):
        """Execute RETURN statement."""
        if 'return_stack' in self.variables and self.variables['return_stack']:
            self.current_line = self.variables['return_stack'].pop()
    
    def _skip_block(self, start_keyword: str, end_keyword: str):
        """Skip a block of code (for function/sub definitions on first pass)."""
        depth = 1
        while self.current_line < len(self.lines):
            line = self.lines[self.current_line].strip().upper()
            if line.startswith(start_keyword):
                depth += 1
            elif line.startswith(end_keyword):
                depth -= 1
                if depth == 0:
                    self.current_line += 1
                    return
            self.current_line += 1
    
    def _execute_try(self):
        """Execute TRY block."""
        self.in_try_block = True
        self.try_stack.append({
            'catch_line': None,
            'finally_line': None,
            'start_line': self.current_line
        })
    
    def _execute_catch(self):
        """Execute CATCH block."""
        if self.try_stack:
            self.try_stack[-1]['catch_line'] = self.current_line
        # Skip to FINALLY or END TRY
        self._skip_to_finally_or_endtry()
    
    def _execute_finally(self):
        """Execute FINALLY block."""
        if self.try_stack:
            self.try_stack[-1]['finally_line'] = self.current_line
        # Skip to END TRY
        self._skip_to_endtry()
    
    def _skip_to_finally_or_endtry(self):
        """Skip to FINALLY or END TRY."""
        depth = 1
        while self.current_line < len(self.lines):
            line = self.lines[self.current_line].strip().upper()
            if line.startswith('TRY'):
                depth += 1
            elif line.startswith('END TRY') or line.startswith('ENDTRY'):
                depth -= 1
                if depth == 0:
                    return
            elif line.startswith('FINALLY') and depth == 1:
                self.current_line += 1
                return
            self.current_line += 1
    
    def _skip_to_endtry(self):
        """Skip to END TRY."""
        depth = 1
        while self.current_line < len(self.lines):
            line = self.lines[self.current_line].strip().upper()
            if line.startswith('TRY'):
                depth += 1
            elif line.startswith('END TRY') or line.startswith('ENDTRY'):
                depth -= 1
                if depth == 0:
                    self.current_line += 1
                    return
            self.current_line += 1
    
    def _handle_exception(self):
        """Handle exception in TRY block."""
        if self.try_stack:
            try_info = self.try_stack.pop()
            if try_info['catch_line']:
                self.current_line = try_info['catch_line']
                self.in_try_block = len(self.try_stack) > 0
            elif try_info['finally_line']:
                self.current_line = try_info['finally_line']
                self.in_try_block = False
            else:
                self.in_try_block = False
    
    def _execute_exit(self, line: str):
        """Execute EXIT statement."""
        line_upper = line.upper()
        if 'FOR' in line_upper or 'NEXT' in line_upper:
            self.current_line = self._find_next_line('NEXT') + 1
        elif 'WHILE' in line_upper or 'WEND' in line_upper:
            self.current_line = self._find_next_line('WEND') + 1
        elif 'DO' in line_upper or 'LOOP' in line_upper:
            self.current_line = self._find_next_line('LOOP') + 1
    
    def _execute_dim(self, line: str):
        """Execute DIM statement for arrays."""
        match = re.match(r'DIM\s+(\w+)\((\d+)\)', line, re.IGNORECASE)
        if match:
            arr_name = match.group(1)
            size = int(match.group(2))
            self.arrays[arr_name] = [None] * (size + 1)
    
    def _execute_foreach(self, line: str):
        """Execute FOREACH loop."""
        match = re.match(r'FOREACH\s+(\w+)\s+IN\s+(\w+)', line, re.IGNORECASE)
        if not match:
            return
        
        item_var = match.group(1)
        collection_var = match.group(2)
        
        collection = self.variables.get(collection_var) or self.arrays.get(collection_var, [])
        
        loop_start = self.current_line
        
        for item in collection:
            self.variables[item_var] = item
            
            # Execute loop body
            next_line = self._find_next_line('NEXT')
            while self.current_line <= next_line:
                self._execute_line()
            
            self.current_line = loop_start
        
        next_line = self._find_next_line('NEXT')
        self.current_line = next_line + 1
    
    def _execute_select(self, line: str):
        """Execute SELECT CASE statement."""
        expr = line[7:].strip()
        value = self._evaluate_expression(expr)
        
        case_found = False
        else_case = None
        end_select = self._find_next_line('END SELECT')
        
        temp_line = self.current_line
        while temp_line <= end_select:
            case_line = self.lines[temp_line].strip().upper()
            if case_line.startswith('CASE '):
                case_expr = case_line[5:].strip()
                if case_expr == 'ELSE':
                    else_case = temp_line
                else:
                    # Evaluate case expression
                    case_values = [self._evaluate_expression(v.strip()) 
                                  for v in case_expr.split(',')]
                    if value in case_values:
                        case_found = temp_line
                        break
            temp_line += 1
        
        # Execute the matching case
        exec_start = case_found if case_found else else_case
        if exec_start:
            exec_start += 1
            while exec_start <= end_select:
                case_line = self.lines[exec_start].strip().upper()
                if case_line.startswith('CASE ') or case_line.startswith('END SELECT'):
                    break
                self._parse_and_execute(self.lines[exec_start])
                exec_start += 1
        
        self.current_line = end_select + 1
    
    def _execute_db_command(self, line: str):
        """Execute database commands."""
        line_upper = line.upper()
        
        if line_upper.startswith('DB.CONNECT'):
            # DB.CONNECT "sqlite" or DB.CONNECT "mysql", "host", "user", "pass", "db"
            args = self._parse_args(line[10:])
            if args and args[0].strip('"').lower() == 'mysql':
                if len(args) >= 5:
                    conn = Database.connect_mysql(
                        args[1].strip('"'), args[2].strip('"'),
                        args[3].strip('"'), args[4].strip('"')
                    )
                else:
                    conn = Database.connect_mysql()
            else:
                conn = Database.connect_sqlite()
            self.variables['DB'] = conn
        
        elif line_upper.startswith('DB.QUERY'):
            # DB.QUERY "SELECT * FROM users WHERE id = ?", 123
            args = self._parse_args(line[8:])
            if len(args) >= 1:
                sql = args[0].strip('"')
                params = [self._evaluate_expression(p) for p in args[1:]]
                
                conn = self.variables.get('DB', Database.connect_sqlite())
                qb = QueryBuilder()
                
                # Simple query execution
                cursor = conn.cursor()
                cursor.execute(sql, params)
                
                if sql.strip().upper().startswith('SELECT'):
                    rows = cursor.fetchall()
                    result = [dict(row) if hasattr(row, 'keys') else row for row in rows]
                else:
                    conn.commit()
                    result = cursor.rowcount
                
                cursor.close()
                self.variables['RESULT'] = result
        
        elif line_upper.startswith('DB.EXECUTE'):
            # Similar to DB.QUERY
            args = self._parse_args(line[10:])
            if len(args) >= 1:
                sql = args[0].strip('"')
                params = [self._evaluate_expression(p) for p in args[1:]]
                
                conn = self.variables.get('DB', Database.connect_sqlite())
                cursor = conn.cursor()
                cursor.execute(sql, params)
                conn.commit()
                result = cursor.rowcount
                cursor.close()
                self.variables['RESULT'] = result
        
        elif line_upper.startswith('DB.FETCHALL'):
            result = self.variables.get('RESULT', [])
            self.variables['ROWS'] = result
        
        elif line_upper.startswith('DB.CLOSE'):
            Database.close_all()
    
    def _execute_http_command(self, line: str):
        """Execute HTTP client commands."""
        line_upper = line.upper()
        
        if line_upper.startswith('HTTP.GET'):
            args = self._parse_args(line[8:])
            if args:
                url = args[0].strip('"')
                result = HTTP.get(url)
                self.variables['HTTP_RESPONSE'] = result
                self.variables['HTTP_STATUS'] = result.get('status', 0)
                self.variables['HTTP_BODY'] = result.get('body', '')
        
        elif line_upper.startswith('HTTP.POST'):
            args = self._parse_args(line[9:])
            if args:
                url = args[0].strip('"')
                data = {}
                if len(args) > 1:
                    # Parse data argument
                    data_arg = args[1]
                    if data_arg.startswith('{') and data_arg.endswith('}'):
                        data = json.loads(data_arg)
                result = HTTP.post(url, data if data else None)
                self.variables['HTTP_RESPONSE'] = result
                self.variables['HTTP_STATUS'] = result.get('status', 0)
                self.variables['HTTP_BODY'] = result.get('body', '')
    
    def _execute_session_command(self, line: str):
        """Execute session commands."""
        line_upper = line.upper()
        
        if line_upper.startswith('SESSION.START'):
            if not self.session:
                self.session = Session.get_current()
        
        elif line_upper.startswith('SESSION.SET'):
            # SESSION.SET "key", value
            args = self._parse_args(line[11:])
            if len(args) >= 2:
                key = args[0].strip('"')
                value = self._evaluate_expression(args[1])
                if self.session:
                    self.session.data[key] = value
        
        elif line_upper.startswith('SESSION.GET'):
            # SESSION.GET "key"
            args = self._parse_args(line[11:])
            if args:
                key = args[0].strip('"')
                if self.session:
                    self.variables['SESSION_VALUE'] = self.session.data.get(key)
        
        elif line_upper.startswith('SESSION.DELETE'):
            # SESSION.DELETE "key"
            args = self._parse_args(line[14:])
            if args:
                key = args[0].strip('"')
                if self.session:
                    self.session.data.pop(key, None)
        
        elif line_upper.startswith('SESSION.DESTROY'):
            if self.session:
                self.session.destroy()
                self.session = None
        
        elif line_upper.startswith('SESSION.SAVE'):
            if self.session:
                self.session.save()
    
    def _execute_template_command(self, line: str):
        """Execute template commands."""
        line_upper = line.upper()
        
        if line_upper.startswith('TEMPLATE.RENDER'):
            # TEMPLATE.RENDER "template.html", {key: value}
            args = self._parse_args(line[15:])
            if args:
                template_file = args[0].strip('"')
                context = {}
                if len(args) > 1:
                    context_arg = args[1]
                    if context_arg.startswith('{') and context_arg.endswith('}'):
                        # Simple JSON-like parsing
                        context = json.loads(context_arg)
                
                template = Template(template_file=template_file)
                output = template.render(context)
                self.output.append(output)
        
        elif line_upper.startswith('TEMPLATE.STRING'):
            # TEMPLATE.STRING "{{ hello }}", {hello: "world"}
            args = self._parse_args(line[15:])
            if len(args) >= 2:
                template_str = args[0].strip('"')
                context_arg = args[1]
                context = json.loads(context_arg) if context_arg.startswith('{') else {}
                
                template = Template(template_str)
                output = template.render(context)
                self.output.append(output)
    
    def _execute_json_command(self, line: str):
        """Execute JSON commands."""
        line_upper = line.upper()
        
        if line_upper.startswith('JSON.PARSE'):
            args = self._parse_args(line[10:])
            if args:
                json_str = args[0].strip('"')
                try:
                    self.variables['JSON_DATA'] = json.loads(json_str)
                except:
                    self.variables['JSON_DATA'] = None
        
        elif line_upper.startswith('JSON.STRINGIFY'):
            args = self._parse_args(line[14:])
            if args:
                data = self.variables.get(args[0], {})
                try:
                    self.variables['JSON_STRING'] = json.dumps(data)
                except:
                    self.variables['JSON_STRING'] = '{}'
    
    def _execute_file_command(self, line: str):
        """Execute file commands."""
        line_upper = line.upper()
        
        if line_upper.startswith('FILE.READ'):
            args = self._parse_args(line[9:])
            if args:
                filepath = args[0].strip('"')
                try:
                    with open(filepath, 'r') as f:
                        self.variables['FILE_CONTENT'] = f.read()
                except Exception as e:
                    self.variables['FILE_CONTENT'] = ''
                    self.variables['ERROR'] = str(e)
        
        elif line_upper.startswith('FILE.WRITE'):
            args = self._parse_args(line[10:])
            if len(args) >= 2:
                filepath = args[0].strip('"')
                content = self._evaluate_expression(args[1])
                try:
                    with open(filepath, 'w') as f:
                        f.write(str(content))
                    self.variables['RESULT'] = True
                except Exception as e:
                    self.variables['RESULT'] = False
                    self.variables['ERROR'] = str(e)
        
        elif line_upper.startswith('FILE.UPLOAD'):
            # Handle file uploads
            if self.files:
                upload_dir = CONFIG.upload_dir
                os.makedirs(upload_dir, exist_ok=True)
                
                uploaded_files = []
                for file_data in self.files:
                    filepath = os.path.join(upload_dir, file_data['name'])
                    with open(filepath, 'wb') as f:
                        f.write(file_data['content'])
                    uploaded_files.append(filepath)
                
                self.variables['UPLOADED_FILES'] = uploaded_files
    
    def _execute_sendmail(self, line: str):
        """Execute SENDMAIL command."""
        # SENDMAIL "to@example.com", "subject", "body", ["from@example.com"]
        args = self._parse_args(line[9:])
        if len(args) >= 3:
            to_addr = args[0].strip('"')
            subject = args[1].strip('"')
            body = args[2].strip('"')
            from_addr = args[3].strip('"') if len(args) > 3 else 'noreply@localhost'
            
            try:
                msg = MIMEText(body)
                msg['Subject'] = subject
                msg['From'] = from_addr
                msg['To'] = to_addr
                
                server = smtplib.SMTP(CONFIG.smtp_host, CONFIG.smtp_port)
                if CONFIG.smtp_user and CONFIG.smtp_pass:
                    server.login(CONFIG.smtp_user, CONFIG.smtp_pass)
                server.send_message(msg)
                server.quit()
                self.variables['RESULT'] = True
            except Exception as e:
                self.variables['RESULT'] = False
                self.variables['ERROR'] = str(e)
    
    def _execute_validate_command(self, line: str):
        """Execute validation commands."""
        line_upper = line.upper()
        
        if line_upper.startswith('VALIDATE.INPUT'):
            # VALIDATE.INPUT value, "type", min_length, max_length
            args = self._parse_args(line[14:])
            if len(args) >= 2:
                value = self._evaluate_expression(args[0])
                rules = {}
                
                # Parse rules from arguments
                if len(args) >= 2:
                    rules['type'] = args[1].strip('"')
                if len(args) >= 3:
                    rules['min_length'] = int(args[2])
                if len(args) >= 4:
                    rules['max_length'] = int(args[3])
                
                valid, message = Security.validate_input(str(value), rules)
                self.variables['VALID'] = valid
                self.variables['ERROR_MESSAGE'] = message
    
    def _execute_redirect(self, line: str):
        """Execute REDIRECT command."""
        url = line[9:].strip().strip('"')
        print(f"Location: {url}")
        print()  # Empty line to end headers
        sys.exit(0)
    
    def _execute_header(self, line: str):
        """Execute HEADER command."""
        header = line[7:].strip().strip('"')
        print(header)
    
    def _evaluate_expression(self, expr: str) -> Any:
        """Evaluate a WebBasic expression."""
        expr = expr.strip()
        
        # Handle string literals
        if (expr.startswith('"') and expr.endswith('"')) or \
           (expr.startswith("'") and expr.endswith("'")):
            return expr[1:-1]
        
        # Handle numeric literals
        try:
            if '.' in expr:
                return float(expr)
            return int(expr)
        except ValueError:
            pass
        
        # Handle array access
        array_match = re.match(r'(\w+)\((\d+)\)', expr)
        if array_match:
            arr_name = array_match.group(1)
            index = int(array_match.group(2))
            if arr_name in self.arrays and 0 <= index < len(self.arrays[arr_name]):
                return self.arrays[arr_name][index]
            return None
        
        # Handle variable access
        if expr in self.variables:
            return self.variables[expr]
        
        # Handle built-in functions
        func_match = re.match(r'(\w+)\((.*)\)', expr)
        if func_match:
            func_name = func_match.group(1).upper()
            args_str = func_match.group(2)
            args = self._parse_args(args_str) if args_str.strip() else []
            return self._call_function(func_name, args)
        
        # Handle operators
        # Simple expression evaluation with safety
        try:
            # Create safe evaluation context
            safe_vars = self.variables.copy()
            safe_vars.update(self.arrays)
            
            # Replace WebBasic operators
            safe_expr = expr.replace('^', '**').replace('MOD', '%')
            
            # Evaluate safely
            result = eval(safe_expr, {"__builtins__": {}}, safe_vars)
            return result
        except:
            return expr
    
    def _call_function(self, func_name: str, args: List[str]) -> Any:
        """Call a built-in function."""
        args_evaluated = [self._evaluate_expression(arg) for arg in args]
        
        # String functions
        if func_name == 'LEFT':
            s, n = str(args_evaluated[0]), int(args_evaluated[1])
            return s[:n]
        elif func_name == 'RIGHT':
            s, n = str(args_evaluated[0]), int(args_evaluated[1])
            return s[-n:]
        elif func_name == 'MID':
            s = str(args_evaluated[0])
            start = int(args_evaluated[1]) - 1
            length = int(args_evaluated[2]) if len(args) > 2 else len(s)
            return s[start:start+length]
        elif func_name == 'LEN':
            return len(str(args_evaluated[0]))
        elif func_name == 'UCASE' or func_name == 'UPPER':
            return str(args_evaluated[0]).upper()
        elif func_name == 'LCASE' or func_name == 'LOWER':
            return str(args_evaluated[0]).lower()
        elif func_name == 'TRIM':
            return str(args_evaluated[0]).strip()
        elif func_name == 'LTRIM':
            return str(args_evaluated[0]).lstrip()
        elif func_name == 'RTRIM':
            return str(args_evaluated[0]).rstrip()
        elif func_name == 'INSTR':
            s, sub = str(args_evaluated[0]), str(args_evaluated[1])
            start = int(args_evaluated[2]) - 1 if len(args) > 2 else 0
            pos = s.find(sub, start)
            return pos + 1 if pos >= 0 else 0
        elif func_name == 'REPLACE':
            s, old, new = str(args_evaluated[0]), str(args_evaluated[1]), str(args_evaluated[2])
            return s.replace(old, new)
        elif func_name == 'SPLIT':
            s, delim = str(args_evaluated[0]), str(args_evaluated[1]) if args else ','
            return s.split(delim)
        elif func_name == 'JOIN':
            arr, delim = args_evaluated[0], str(args_evaluated[1]) if len(args) > 1 else ','
            return delim.join(str(x) for x in arr)
        elif func_name == 'CHR':
            return chr(int(args_evaluated[0]))
        elif func_name == 'ASC':
            return ord(str(args_evaluated[0])[0])
        elif func_name == 'STRING':
            n, char = int(args_evaluated[0]), str(args_evaluated[1])[0]
            return char * n
        elif func_name == 'SPACE':
            return ' ' * int(args_evaluated[0])
        elif func_name == 'STR':
            return str(args_evaluated[0])
        elif func_name == 'VAL':
            try:
                return float(args_evaluated[0])
            except:
                return 0
        
        # Numeric functions
        elif func_name == 'ABS':
            return abs(float(args_evaluated[0]))
        elif func_name == 'INT':
            return int(float(args_evaluated[0]))
        elif func_name == 'FIX':
            return int(float(args_evaluated[0]))
        elif func_name == 'ROUND':
            n = float(args_evaluated[0])
            decimals = int(args_evaluated[1]) if len(args) > 1 else 0
            return round(n, decimals)
        elif func_name == 'SQR':
            return math.sqrt(float(args_evaluated[0]))
        elif func_name == 'EXP':
            return math.exp(float(args_evaluated[0]))
        elif func_name == 'LOG':
            return math.log(float(args_evaluated[0]))
        elif func_name == 'LOG10':
            return math.log10(float(args_evaluated[0]))
        elif func_name == 'SIN':
            return math.sin(float(args_evaluated[0]))
        elif func_name == 'COS':
            return math.cos(float(args_evaluated[0]))
        elif func_name == 'TAN':
            return math.tan(float(args_evaluated[0]))
        elif func_name == 'ATN':
            return math.atan(float(args_evaluated[0]))
        elif func_name == 'SGN':
            n = float(args_evaluated[0])
            return 1 if n > 0 else (-1 if n < 0 else 0)
        elif func_name == 'RND':
            return random.random()
        elif func_name == 'RANDOMIZE':
            random.seed()
            return None
        
        # Date/Time functions
        elif func_name == 'NOW':
            return datetime.now()
        elif func_name == 'DATE':
            return datetime.now().date()
        elif func_name == 'TIME':
            return datetime.now().time()
        elif func_name == 'YEAR':
            dt = args_evaluated[0]
            if isinstance(dt, datetime):
                return dt.year
            return datetime.now().year
        elif func_name == 'MONTH':
            dt = args_evaluated[0]
            if isinstance(dt, datetime):
                return dt.month
            return datetime.now().month
        elif func_name == 'DAY':
            dt = args_evaluated[0]
            if isinstance(dt, datetime):
                return dt.day
            return datetime.now().day
        elif func_name == 'HOUR':
            dt = args_evaluated[0]
            if isinstance(dt, datetime):
                return dt.hour
            return datetime.now().hour
        elif func_name == 'MINUTE':
            dt = args_evaluated[0]
            if isinstance(dt, datetime):
                return dt.minute
            return datetime.now().minute
        elif func_name == 'SECOND':
            dt = args_evaluated[0]
            if isinstance(dt, datetime):
                return dt.second
            return datetime.now().second
        elif func_name == 'DATEDIFF':
            # DATEDIFF("day", date1, date2)
            unit = str(args_evaluated[0]).lower()
            dt1 = args_evaluated[1]
            dt2 = args_evaluated[2]
            if not isinstance(dt1, datetime):
                dt1 = datetime.now()
            if not isinstance(dt2, datetime):
                dt2 = datetime.now()
            diff = dt2 - dt1
            if unit == 'day' or unit == 'days':
                return diff.days
            elif unit == 'hour' or unit == 'hours':
                return diff.total_seconds() / 3600
            elif unit == 'minute' or unit == 'minutes':
                return diff.total_seconds() / 60
            elif unit == 'second' or unit == 'seconds':
                return diff.total_seconds()
            elif unit == 'month' or unit == 'months':
                return (dt2.year - dt1.year) * 12 + (dt2.month - dt1.month)
            elif unit == 'year' or unit == 'years':
                return dt2.year - dt1.year
            return diff.days
        elif func_name == 'DATEADD':
            # DATEADD("day", n, date)
            unit = str(args_evaluated[0]).lower()
            n = int(args_evaluated[1])
            dt = args_evaluated[2]
            if not isinstance(dt, datetime):
                dt = datetime.now()
            if unit == 'day' or unit == 'days':
                return dt + timedelta(days=n)
            elif unit == 'hour' or unit == 'hours':
                return dt + timedelta(hours=n)
            elif unit == 'minute' or unit == 'minutes':
                return dt + timedelta(minutes=n)
            elif unit == 'month' or unit == 'months':
                month = dt.month + n
                year = dt.year + (month - 1) // 12
                month = ((month - 1) % 12) + 1
                return dt.replace(year=year, month=month)
            elif unit == 'year' or unit == 'years':
                return dt.replace(year=dt.year + n)
            return dt
        elif func_name == 'FORMAT':
            # FORMAT(date, "format") or FORMAT(number, "format")
            value = args_evaluated[0]
            fmt = str(args_evaluated[1])
            if isinstance(value, datetime):
                # Convert WebBasic format to Python strftime
                py_fmt = fmt.replace('yyyy', '%Y').replace('yy', '%y')
                py_fmt = py_fmt.replace('MM', '%m').replace('dd', '%d')
                py_fmt = py_fmt.replace('HH', '%H').replace('mm', '%M').replace('ss', '%S')
                return value.strftime(py_fmt)
            return str(value)
        
        # Array functions
        elif func_name == 'UBOUND':
            arr_name = args_evaluated[0]
            if arr_name in self.arrays:
                return len(self.arrays[arr_name]) - 1
            return -1
        elif func_name == 'LBOUND':
            return 0
        
        # Type conversion
        elif func_name == 'CSNG':
            return float(args_evaluated[0])
        elif func_name == 'CDBL':
            return float(args_evaluated[0])
        elif func_name == 'CLNG':
            return int(float(args_evaluated[0]))
        elif func_name == 'CINT':
            return int(float(args_evaluated[0]))
        elif func_name == 'CSRT':
            return str(args_evaluated[0])
        elif func_name == 'CDATE':
            return datetime.now()  # Simplified
        
        # Other functions
        elif func_name == 'ISEMPTY':
            return args_evaluated[0] is None or args_evaluated[0] == ''
        elif func_name == 'ISNULL':
            return args_evaluated[0] is None
        elif func_name == 'ISNUMERIC':
            try:
                float(args_evaluated[0])
                return True
            except:
                return False
        elif func_name == 'ISDATE':
            return isinstance(args_evaluated[0], datetime)
        elif func_name == 'VARTYPE':
            val = args_evaluated[0]
            if val is None:
                return 'Null'
            elif isinstance(val, bool):
                return 'Boolean'
            elif isinstance(val, int):
                return 'Integer'
            elif isinstance(val, float):
                return 'Double'
            elif isinstance(val, str):
                return 'String'
            elif isinstance(val, datetime):
                return 'Date'
            elif isinstance(val, list):
                return 'Array'
            return 'Object'
        
        # Import math and random for above functions
        import math
        import random
        
        return None
    
    def _parse_args(self, args_str: str) -> List[str]:
        """Parse function arguments."""
        args = []
        current = ''
        in_quotes = False
        quote_char = None
        paren_depth = 0
        
        for char in args_str:
            if char in '"\'':
                if not in_quotes:
                    in_quotes = True
                    quote_char = char
                elif char == quote_char:
                    in_quotes = False
                    quote_char = None
                current += char
            elif char == '(' and not in_quotes:
                paren_depth += 1
                current += char
            elif char == ')' and not in_quotes:
                paren_depth -= 1
                current += char
            elif char == ',' and not in_quotes and paren_depth == 0:
                args.append(current.strip())
                current = ''
            else:
                current += char
        
        if current.strip():
            args.append(current.strip())
        
        return args
    
    def _flush_output(self):
        """Flush output to stdout."""
        # Send session cookie if session exists
        if self.session:
            self.session.save()
        
        # Output all collected content
        for line in self.output:
            print(line)

# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

def main():
    """Main entry point for WebBasic interpreter."""
    # Get source code
    source = ''
    
    # Check if running as CGI
    if os.environ.get('GATEWAY_INTERFACE'):
        # CGI mode - read from file based on PATH_INFO or default
        script_path = os.environ.get('PATH_TRANSLATED', '')
        if not script_path:
            script_path = os.path.join(CONFIG.script_dir, 'index.bas')
        
        if os.path.exists(script_path):
            with open(script_path, 'r') as f:
                source = f.read()
        else:
            print("Content-Type: text/html\n")
            print("<h1>Error: Script not found</h1>")
            return
    else:
        # Command line mode - read from file argument or stdin
        if len(sys.argv) > 1:
            script_path = sys.argv[1]
            if os.path.exists(script_path):
                with open(script_path, 'r') as f:
                    source = f.read()
            else:
                print(f"Error: File not found: {script_path}", file=sys.stderr)
                sys.exit(1)
        else:
            # Read from stdin
            source = sys.stdin.read()
    
    # Run interpreter
    interpreter = WebBasicInterpreter()
    interpreter.initialize_cgi()
    
    try:
        interpreter.run(source)
    except Exception as e:
        if CONFIG.debug:
            print(f"Content-Type: text/html\n")
            print(f"<h1>Runtime Error</h1>")
            print(f"<pre>{str(e)}</pre>")
            print(f"<pre>{''.join(traceback.format_tb(e.__traceback__))}</pre>")
        else:
            print(f"Content-Type: text/html\n")
            print(f"<h1>Internal Server Error</h1>")
    
    finally:
        Database.close_all()

if __name__ == '__main__':
    main()
