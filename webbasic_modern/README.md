# WebBasic Modern v2.0

A modernized WebBasic interpreter for building dynamic web applications with SQLite/MySQL database support.

## Features

### Core Language
- Classic WebBasic syntax (QBasic/QuickBasic subset)
- CGI integration with automatic form/query variable creation
- Control structures: IF/THEN/ENDIF, SELECT CASE, FOR/NEXT, WHILE/WEND, DO/LOOP
- GOTO/GOSUB/RETURN for legacy compatibility
- TRY/CATCH/FINALLY exception handling
- FOREACH loops for array iteration

### Database Support
- **SQLite** built-in (no additional dependencies)
- **MySQL** support (requires mysql-connector-python)
- Prepared statements for SQL injection protection
- Fluent query builder pattern
- Transactions with commit/rollback

### Web Development
- Template engine with `{{ }}` syntax and filters
- Session management with flash messages
- File upload handling
- HTTP client (GET/POST/PUT/DELETE)
- JSON parse/stringify
- REST API support

### Security
- XSS protection with auto-escaping
- CSRF token generation/validation
- Input validation (email, integer, length, pattern)
- Password hashing with bcrypt
- Secure session cookies

### Built-in Functions
- 37+ string functions (LEFT$, RIGHT$, MID$, LEN, etc.)
- 19+ numeric functions (ABS, SQR, SIN, COS, etc.)
- 8+ date/time functions (NOW, DATEADD, DATEDIFF, etc.)
- Array functions (UBOUND, LBOUND)
- Type conversion functions (CINT, CDBL, CSRT, etc.)

## Installation

```bash
# Clone or download the interpreter
cd webbasic_modern

# Install Python dependencies
pip install bcrypt mysql-connector-python

# Make executable
chmod +x webbasic.py
```

## Configuration

Create a `webbasics.ini` file:

```ini
[General]
script_dir = /var/www/webbasic
upload_dir = /tmp/uploads
max_upload_size = 10485760
session_timeout = 3600
debug = true

[Database]
db_sqlite_path = /var/www/data/app.db
db_mysql_host = localhost
db_mysql_user = root
db_mysql_pass = password
db_mysql_name = webbasic

[Security]
csrf_enabled = true
xss_protection = true

[Email]
smtp_host = localhost
smtp_port = 25
smtp_user = 
smtp_pass = 
```

## Usage

### Command Line

```bash
# Run a script
python webbasic.py script.bas

# Or pipe code
echo 'PRINT "Hello World"' | python webbasic.py
```

### CGI Mode

Configure your web server to execute `.bas` files through the interpreter:

**Apache (.htaccess):**
```apache
AddHandler cgi-script .bas
Action application/x-webbasic /cgi-bin/webbasic.py
AddType application/x-webbasic .bas
```

**Nginx:**
```nginx
location ~ \.bas$ {
    fastcgi_pass unix:/var/run/fcgiwrap.socket;
    include fastcgi_params;
    fastcgi_param SCRIPT_FILENAME /path/to/webbasic.py;
    fastcgi_param PATH_TRANSLATED $document_root$fastcgi_script_name;
}
```

## Example Scripts

### Hello World
```basic
' hello.bas
HEADER "Content-Type: text/html"
PRINT "<h1>Hello World!</h1>"
PRINT "Current time: " + NOW
```

### Database Query
```basic
' users.bas
DB.CONNECT "sqlite"
DB.QUERY "SELECT * FROM users WHERE active = ?", 1

FOREACH user IN ROWS
    PRINT user("username") + " - " + user("email")
NEXT

DB.CLOSE
```

### Form Handling
```basic
' form.bas
IF REQUEST_METHOD = "POST" THEN
    name = request_data("name")
    email = request_data("email")
    
    VALIDATE.INPUT email, "email"
    IF NOT VALID THEN
        PRINT "Invalid email: " + ERROR_MESSAGE
    ELSE
        SESSION.SET "user_name", name
        REDIRECT "welcome.bas"
    END IF
END IF

PRINT "<form method='POST'>"
PRINT "  <input name='name' placeholder='Name'>"
PRINT "  <input name='email' placeholder='Email'>"
PRINT "  <button>Submit</button>"
PRINT "</form>"
```

### REST API
```basic
' api.bas
HEADER "Content-Type: application/json"

SELECT CASE REQUEST_METHOD
    CASE "GET"
        DB.QUERY "SELECT * FROM products"
        JSON_DATA = ROWS
        JSON.STRINGIFY JSON_DATA
        PRINT JSON_STRING
    
    CASE "POST"
        name = request_data("name")
        price = VAL(request_data("price"))
        DB.QUERY "INSERT INTO products (name, price) VALUES (?, ?)", name, price
        PRINT "{\"id\": " + STR(RESULT) + "}"
END SELECT
```

### Template Rendering
```basic
' template.bas
template = "<h1>{{title}}</h1>{% for item in items %}<p>{{item}}</p>{% endfor %}"

context = {
    "title": "My Page",
    "items": ["Item 1", "Item 2", "Item 3"]
}

TEMPLATE.STRING template, context
```

## API Reference

### Database Commands
- `DB.CONNECT "sqlite"` - Connect to SQLite
- `DB.CONNECT "mysql", "host", "user", "pass", "db"` - Connect to MySQL
- `DB.QUERY sql, params...` - Execute query with parameters
- `DB.EXECUTE sql, params...` - Execute non-query SQL
- `DB.FETCHALL` - Fetch all rows from last query
- `DB.CLOSE` - Close all connections

### Session Commands
- `SESSION.START` - Start/resume session
- `SESSION.SET "key", value` - Set session variable
- `SESSION.GET "key"` - Get session variable
- `SESSION.DELETE "key"` - Remove session variable
- `SESSION.DESTROY` - Destroy session
- `SESSION.SAVE` - Save session and send cookie

### Template Commands
- `TEMPLATE.RENDER "file.html", context` - Render template file
- `TEMPLATE.STRING template_str, context` - Render template string

### JSON Commands
- `JSON.PARSE json_string` - Parse JSON into object
- `JSON.STRINGIFY object` - Convert object to JSON string

### HTTP Commands
- `HTTP.GET url` - Make GET request
- `HTTP.POST url, data` - Make POST request
- Response stored in `HTTP_RESPONSE`, `HTTP_STATUS`, `HTTP_BODY`

### Validation Commands
- `VALIDATE.INPUT value, "type", min_len, max_len` - Validate input
- Result in `VALID` (boolean) and `ERROR_MESSAGE`

### Security Functions
- `Security.escape_html(text)` - Escape HTML special characters
- `Security.generate_csrf_token()` - Generate CSRF token
- `Security.hash_password(password)` - Hash password with bcrypt
- `Security.verify_password(password, hash)` - Verify password

## Built-in Functions

### String Functions
- `LEFT$(str, n)`, `RIGHT$(str, n)`, `MID$(str, start, len)`
- `LEN(str)`, `UCASE$(str)`, `LCASE$(str)`
- `TRIM$(str)`, `LTRIM$(str)`, `RTRIM$(str)`
- `INSTR(str, sub)`, `REPLACE$(str, old, new)`
- `SPLIT$(str, delim)`, `JOIN$(arr, delim)`
- `CHR$(n)`, `ASC(str)`, `STRING$(n, char)`, `SPACE$(n)`

### Numeric Functions
- `ABS(n)`, `INT(n)`, `FIX(n)`, `ROUND(n, decimals)`
- `SQR(n)`, `EXP(n)`, `LOG(n)`, `LOG10(n)`
- `SIN(n)`, `COS(n)`, `TAN(n)`, `ATN(n)`
- `SGN(n)`, `RND`, `RANDOMIZE`

### Date/Time Functions
- `NOW`, `DATE$`, `TIME$`
- `YEAR(dt)`, `MONTH(dt)`, `DAY(dt)`
- `HOUR(dt)`, `MINUTE(dt)`, `SECOND(dt)`
- `DATEDIFF(unit, dt1, dt2)`
- `DATEADD(unit, n, dt)`
- `FORMAT(dt, "yyyy-MM-dd HH:mm:ss")`

### Type Conversion
- `CINT(x)`, `CLNG(x)`, `CSNG(x)`, `CDBL(x)`
- `CSRT$(x)`, `CDATE(x)`

### Type Checking
- `ISEMPTY(x)`, `ISNULL(x)`, `ISNUMERIC(x)`, `ISDATE(x)`
- `VARTYPE$(x)` - Returns type name

## License

MIT License - Feel free to use and modify for your projects.
