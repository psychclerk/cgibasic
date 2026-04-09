# WebBasic Modern Specification (v2.0)
## Dynamic Web + Database Application Language

### 1. Overview
WebBasic Modern is a server-side scripting language designed for rapid development of dynamic web applications with built-in database support (SQLite/MySQL). It retains the simplicity of classic WebBasic while adding modern features for security, modularity, and data handling.

**Target Use Cases:**
- Dynamic HTML generation
- REST API backends
- Database-driven CRUD applications
- Form processing and file uploads
- Session management and authentication

---

### 2. Core Language Features

#### 2.1 Variables & Types
- **Automatic Typing**: Variables created on first use
- **Type Suffixes**: 
  - `name$` = String
  - `count#` = Double/Float
  - `id%` = Integer
  - `created@` = DateTime
- **Strict Mode**: `OPTION STRICT` requires explicit declaration with `DIM`
- **Modern Types**: 
  - `BOOLEAN` (TRUE/FALSE)
  - `ARRAY` (indexed and associative)
  - `OBJECT` (key-value pairs)
  - `NULL` support

#### 2.2 Operators
- **Math**: `+`, `-`, `*`, `/`, `^` (power), `%` (modulo)
- **String**: `+` (concatenation), `&` (alternative concat)
- **Comparison**: `=`, `<>`, `<`, `>`, `<=`, `>=`, `LIKE`, `IS NULL`
- **Logical**: `AND`, `OR`, `NOT`, `XOR`
- **Null Coalescing**: `??` (returns right operand if left is NULL)
- **Safe Navigation**: `?.` (access object properties safely)

#### 2.3 Control Structures
```basic
' Conditional
IF condition THEN
    ' code
ELSEIF other_condition THEN
    ' code
ELSE
    ' code
ENDIF

' Switch/Case
SELECT CASE variable
    CASE "value1"
        ' code
    CASE "value2", "value3"
        ' code
    CASE ELSE
        ' code
END SELECT

' Loops
FOR i = 1 TO 10 STEP 2
    ' code
NEXT i

FOREACH item IN array
    ' code
NEXT item

DO WHILE condition
    ' code
LOOP

WHILE condition
    ' code
WEND

' Modern Loop with Index
FOREACH key, value IN associative_array
    PRINT key; ": "; value
NEXT

' Exception Handling
TRY
    ' risky code
CATCH error AS Exception
    PRINT "Error: "; error.message
FINALLY
    ' cleanup code
END TRY
```

#### 2.4 Functions & Subroutines
```basic
' Standard Function
FUNCTION CalculateTax(amount AS DOUBLE, rate AS DOUBLE) AS DOUBLE
    RETURN amount * rate
END FUNCTION

' Subroutine (no return)
SUB DisplayHeader(title AS STRING)
    ECHO "<h1>"; title; "</h1>"
END SUB

' Optional Parameters
FUNCTION Greet(name AS STRING, greeting AS STRING = "Hello") AS STRING
    RETURN greeting + ", " + name
END FUNCTION

' Variadic Functions
FUNCTION SumAll(ParamArray numbers() AS DOUBLE) AS DOUBLE
    ' Process variable arguments
END FUNCTION

' Lambda/Anonymous Functions
LET callback = FUNCTION(x) RETURN x * 2 END FUNCTION
```

---

### 3. Web & HTTP Features

#### 3.1 Automatic CGI Variables
All form fields, query parameters, and cookies automatically become variables:
```basic
' URL: /page.bas?user=john&age=25
PRINT user$      ' Outputs: john
PRINT age%       ' Outputs: 25

' POST form field "email"
PRINT email$

' Cookie "session_id"
PRINT session_id$
```

#### 3.2 Output Methods
```basic
' Literal HTML (auto-escaped in strict mode)
ECHO "<p>Hello World</p>"
ECHO! "<p>Raw HTML</p>"  ' Unescaped

' Evaluated expressions
PRINT "User: "; user$
WRITE "<div>"; count#; "</div>"

' Template Syntax
TEMPLATE "user_template.html" WITH {name: user$, age: age%}

' Inline Template
ECHO {{
    <html>
    <body>
        <h1>{{ title$ }}</h1>
        <p>{{ content$ }}</p>
    </body>
    </html>
}}
```

#### 3.3 HTTP Request/Response
```basic
' Access HTTP headers
PRINT REQUEST.headers$("content-type")
PRINT REQUEST.method$      ' GET, POST, PUT, DELETE
PRINT REQUEST.url$         ' Current URL
PRINT REQUEST.ip$          ' Client IP

' Set response headers
RESPONSE.SetHeader "Content-Type", "application/json"
RESPONSE.SetCookie "user", user$, expires: DATEADD("d", 7, NOW())

' Redirect
RESPONSE.Redirect "/dashboard.bas"

' Status codes
RESPONSE.Status = 404
ECHO "Page not found"

' JSON Response
RESPONSE.JSON({status: "success", data: result})
```

#### 3.4 File Uploads
```basic
' Check for uploaded files
IF FILEUPLOADED("document") THEN
    LET filename$ = FILEUPLOADNAME$("document")
    LET filesize# = FILEUPLOADSIZE("document")
    
    ' Save to directory
    FILEUPLOADSAVE "document", "/uploads/" + filename$
    
    ' Get temporary path
    LET temp_path$ = FILEUPLOADPATH$("document")
END IF

' Multiple files
FOREACH file IN FILEUPLOADALL$("documents")
    PRINT file.name$; " ("; file.size#; " bytes)"
NEXT
```

#### 3.5 Sessions & Authentication
```basic
' Start session
SESSION.Start()

' Store session data
SESSION.Set "user_id", user_id%
SESSION.Set "role", role$

' Retrieve session data
LET current_user% = SESSION.Get("user_id")
LET user_role$ = SESSION.Get("role", default: "guest")

' Check if exists
IF SESSION.Exists("logged_in") THEN
    ' User is logged in
END IF

' Destroy session
SESSION.Destroy()

' Flash messages (one-time)
SESSION.Flash "error", "Invalid credentials"
' On next request:
PRINT SESSION.FlashGet("error")
```

---

### 4. Database Features

#### 4.1 Database Connection
```basic
' SQLite (built-in, no setup needed)
DB.Connect "sqlite", "database.db"

' MySQL/MariaDB
DB.Connect "mysql", _
    host: "localhost", _
    database: "myapp", _
    user: "dbuser", _
    password: "secret", _
    port: 3306

' Connection pooling (automatic)
DB.PoolSize = 10
DB.PoolTimeout = 30
```

#### 4.2 Prepared Statements (SQL Injection Protection)
```basic
' Parameterized Query
LET sql$ = "SELECT * FROM users WHERE id = ? AND status = ?"
DB.Prepare sql$, user_id%, "active"

' Execute and fetch
WHILE DB.Fetch(row)
    PRINT row.name$
    PRINT row.email$
WEND

' Insert with auto-generated ID
LET insert_sql$ = "INSERT INTO users (name, email) VALUES (?, ?)"
DB.Execute insert_sql$, name$, email$
LET new_id% = DB.LastInsertID()

' Update
LET update_sql$ = "UPDATE users SET name = ? WHERE id = ?"
DB.Execute update_sql$, new_name$, user_id%
PRINT DB.RowsAffected(); " rows updated"

' Delete
LET delete_sql$ = "DELETE FROM sessions WHERE expired < ?"
DB.Execute delete_sql$, NOW()
```

#### 4.3 Query Builder (Fluent Interface)
```basic
' Select with chaining
DB.Table("users") _
    .Select("id", "name", "email") _
    .Where("status", "=", "active") _
    .Where("created_at", ">", DATEADD("d", -30, NOW())) _
    .OrderBy("name", "ASC") _
    .Limit(10) _
    .Offset(0) _
    .Execute(result)

FOREACH user IN result
    PRINT user.name$
NEXT

' Insert
DB.Table("products") _
    .Insert({ _
        name: "Widget", _
        price: 19.99, _
        stock: 100 _
    })

' Update
DB.Table("users") _
    .Where("id", "=", user_id%) _
    .Update({ _
        last_login: NOW(), _
        login_count: DB.Raw("login_count + 1") _
    })

' Delete
DB.Table("temp_data") _
    .Where("created_at", "<", DATEADD("h", -24, NOW())) _
    .Delete()
```

#### 4.4 Transactions
```basic
TRY
    DB.BeginTransaction()
    
    ' Multiple operations
    DB.Execute "INSERT INTO orders ...", order_data
    DB.Execute "UPDATE inventory ...", inventory_data
    DB.Execute "INSERT INTO audit_log ...", log_data
    
    DB.Commit()
    PRINT "Order completed successfully"
    
CATCH error AS DBException
    DB.Rollback()
    PRINT "Transaction failed: "; error.message$
END TRY
```

#### 4.5 Migrations & Schema
```basic
' Create table
DB.Schema.CreateTable "users", _
    columns: { _
        id: "INTEGER PRIMARY KEY AUTOINCREMENT", _
        name: "VARCHAR(100) NOT NULL", _
        email: "VARCHAR(255) UNIQUE NOT NULL", _
        password_hash: "VARCHAR(255) NOT NULL", _
        created_at: "DATETIME DEFAULT CURRENT_TIMESTAMP", _
        updated_at: "DATETIME" _
    }, _
    indexes: { _
        idx_email: "email", _
        idx_created: "created_at" _
    }

' Alter table
DB.Schema.AlterTable "users" _
    .AddColumn("phone", "VARCHAR(20)") _
    .AddIndex("idx_phone", "phone") _
    .Execute()

' Drop table
DB.Schema.DropTable "temp_logs"

' Check existence
IF DB.Schema.TableExists("users") THEN
    ' Table exists
END IF
```

#### 4.6 ORM-Lite (Object Relational Mapping)
```basic
' Define model
CLASS User EXTENDS DB.Model
    PROPERTY id AS INTEGER
    PROPERTY name AS STRING
    PROPERTY email AS STRING
    PROPERTY created_at AS DATETIME
    
    METHOD FindByEmail(email$ AS STRING) AS User
        RETURN DB.Model.Find("users", {email: email$})
    END METHOD
    
    METHOD GetOrders() AS Array
        RETURN DB.Model.HasMany("orders", "user_id", ME.id)
    END METHOD
END CLASS

' Usage
LET user AS User = User.FindByEmail("john@example.com")
PRINT user.name$

LET orders = user.GetOrders()
FOREACH order IN orders
    PRINT order.total#
NEXT

' CRUD operations
LET new_user AS NEW User
new_user.name$ = "Jane Doe"
new_user.email$ = "jane@example.com"
new_user.Save()

user.Delete()
```

---

### 5. File System Operations

#### 5.1 File Reading/Writing
```basic
' Read entire file
LET content$ = FILE.Read("config.json")

' Read line by line
OPEN "data.txt" FOR INPUT AS #1
WHILE NOT EOF(1)
    LINE INPUT #1, line$
    PRINT line$
WEND
CLOSE #1

' Write file
FILE.Write "output.txt", "Hello World"

' Append to file
FILE.Append "log.txt", NOW() + " - Event occurred" + CHR$(10)

' JSON file operations
LET config = FILE.ReadJSON("config.json")
FILE.WriteJSON "settings.json", settings_object
```

#### 5.2 Directory Operations
```basic
' Create directory
DIR.Make "/uploads/user_"; user_id%

' List files
LET files() = DIR.List("/uploads", pattern: "*.jpg")
FOREACH file IN files()
    PRINT file.name$
NEXT

' Check existence
IF FILE.Exists("database.db") THEN
    ' File exists
END IF

IF DIR.Exists("/tmp") THEN
    ' Directory exists
END IF

' Delete
FILE.Delete "old_file.txt"
DIR.Delete "/temp_folder", recursive: TRUE
```

#### 5.3 Path Utilities
```basic
LET base_path$ = PATH.Base(__FILE__)
LET dir_path$ = PATH.Dir(__FILE__)
LET extension$ = PATH.Ext("file.txt")  ' Returns: .txt
LET full_path$ = PATH.Join("/var", "www", "uploads", filename$)
```

---

### 6. Security Features

#### 6.1 Input Validation
```basic
' Built-in validators
IF VALIDATE.Email(email$) THEN
    ' Valid email
END IF

IF VALIDATE.Integer(age$, min: 0, max: 120) THEN
    ' Valid age
END IF

IF VALIDATE.Required(field$) AND VALIDATE.Length(field$, min: 3, max: 50) THEN
    ' Required and within length
END IF

' Custom validation rules
VALIDATE.AddRule "strong_password", FUNCTION(pw) _
    RETURN LEN(pw) >= 8 AND INSTR(pw, "!") > 0 _
END FUNCTION

IF VALIDATE.Custom(password$, "strong_password") THEN
    ' Strong password
END IF
```

#### 6.2 XSS Protection
```basic
' Auto-escaping in strict mode
ECHO user_input$  ' Automatically escaped

' Explicit escaping
PRINT HTML.Escape("<script>alert('xss')</script>")
' Outputs: &lt;script&gt;alert(&#39;xss&#39;)&lt;/script&gt;

' Allow specific tags
PRINT HTML.AllowTags(user_content$, allowed: "p,br,strong,em")
```

#### 6.3 CSRF Protection
```basic
' Generate token
LET csrf_token$ = CSRF.Token()
ECHO "<input type='hidden' name='csrf_token' value='"; csrf_token$; "'>"

' Validate token
IF CSRF.Validate(REQUEST.post$("csrf_token")) THEN
    ' Token valid, process form
ELSE
    RESPONSE.Status = 403
    ECHO "Invalid CSRF token"
END IF
```

#### 6.4 Password Hashing
```basic
' Hash password
LET hash$ = PASSWORD.Hash(plain_password$, cost: 12)

' Verify password
IF PASSWORD.Verify(plain_password$, hash$) THEN
    ' Password correct
END IF

' Check if rehash needed
IF PASSWORD.NeedsRehash(hash$, cost: 14) THEN
    LET new_hash$ = PASSWORD.Hash(plain_password$, cost: 14)
    ' Update database with new hash
END IF
```

#### 6.5 Environment Variables
```basic
' Secure access to env vars
LET db_password$ = ENV.GetSecure("DB_PASSWORD")
LET api_key$ = ENV.GetSecure("API_KEY", required: TRUE)

' Check if running in production
IF ENV.IsProduction() THEN
    ' Production settings
ELSE
    ' Development settings
END IF
```

---

### 7. Modern Utility Functions

#### 7.1 String Functions
```basic
LEN(str$)           ' Length
LEFT$(str$, n)      ' Left n characters
RIGHT$(str$, n)     ' Right n characters
MID$(str$, start, length)  ' Substring
INSTR(str$, search$)       ' Find substring
REPLACE$(str$, find$, replace$)  ' Replace all
TRIM$(str$)         ' Remove whitespace
UPPER$(str$)        ' Uppercase
LOWER$(str$)        ' Lowercase
SPLIT$(str$, delimiter$)    ' Return array
JOIN$(array(), delimiter$)  ' Return string
STRINGS(n, char$)   ' Repeat character
FORMAT$(number#, format$)   ' Number formatting
SPRINTF(format$, args...)   ' C-style formatting
```

#### 7.2 Date/Time Functions
```basic
NOW()               ' Current datetime
DATE()              ' Current date
TIME()              ' Current time
DATEADD(interval$, number, date)  ' Add/subtract time
DATEDIFF(interval$, date1, date2) ' Difference
DATEPART(interval$, date)         ' Extract part
DATEFORMAT(date, format$)         ' Format date
PARSEDATETIME(str$, format$)      ' Parse string to date
TIMESTAMP()         ' Unix timestamp
DATETIMEFROMTIMESTAMP(ts)  ' Timestamp to datetime
```

#### 7.3 Array Functions
```basic
ARRAY_PUSH(array(), value)      ' Add to end
ARRAY_POP(array())              ' Remove from end
ARRAY_SHIFT(array())            ' Remove from start
ARRAY_UNSHIFT(array(), value)   ' Add to start
ARRAY_LENGTH(array())           ' Get length
ARRAY_KEYS(array())             ' Get keys
ARRAY_VALUES(array())           ' Get values
ARRAY_IN_ARRAY(needle, haystack) ' Check existence
ARRAY_MERGE(array1(), array2()) ' Merge arrays
ARRAY_FILTER(array(), callback) ' Filter elements
ARRAY_MAP(array(), callback)    ' Transform elements
ARRAY_REDUCE(array(), callback, initial) ' Reduce to single value
ARRAY_SORT(array())             ' Sort array
ARRAY_REVERSE(array())          ' Reverse array
```

#### 7.4 JSON Functions
```basic
JSON_PARSE(json_string$)        ' Parse JSON to object/array
JSON_STRINGIFY(object)          ' Convert to JSON string
JSON_ENCODE(object)             ' Alias for STRINGIFY
JSON_DECODE(json_string$)       ' Alias for PARSE
JSON_VALID(json_string$)        ' Check if valid JSON
JSON_GET(object, path$)         ' Get nested value with dot notation
JSON_SET(object, path$, value)  ' Set nested value
```

#### 7.5 HTTP Client
```basic
' GET request
LET response = HTTP.GET("https://api.example.com/users", _
    headers: {Authorization: "Bearer "; api_key$}, _
    timeout: 30)

PRINT response.status%
PRINT response.body$
PRINT response.headers$("content-type")

' POST request
LET post_data = {name: "John", email: "john@example.com"}
LET response = HTTP.POST("https://api.example.com/users", _
    json: post_data, _
    headers: {"Content-Type": "application/json"})

' PUT/PATCH/DELETE
HTTP.PUT url$, data
HTTP.PATCH url$, data
HTTP.DELETE url$

' File upload via HTTP
HTTP.POST url$, _
    files: {document: "/path/to/file.pdf"}, _
    fields: {description: "My document"}
```

#### 7.6 Email (SMTP)
```basic
EMAIL.Send _
    from: "noreply@example.com", _
    to: "user@example.com", _
    cc: "admin@example.com", _
    subject: "Welcome!", _
    body: "Hello, welcome to our service.", _
    html: TRUE, _
    attachments: {"/path/to/manual.pdf"}, _
    smtp: { _
        host: "smtp.example.com", _
        port: 587, _
        user: "smtp_user", _
        password: ENV.GetSecure("SMTP_PASSWORD"), _
        tls: TRUE _
    }
```

---

### 8. Graphics & Image Processing

#### 8.1 Image Creation
```basic
' Create blank image
LET img = IMAGE.Create(800, 600)

' Load existing image
LET photo = IMAGE.Load("photo.jpg")

' Drawing operations
IMAGE.Fill img, RGB(255, 255, 255)  ' White background
IMAGE.Line img, 0, 0, 800, 600, RGB(0, 0, 0)
IMAGE.Rectangle img, 100, 100, 200, 200, RGB(255, 0, 0), filled: TRUE
IMAGE.Circle img, 400, 300, 50, RGB(0, 255, 0)
IMAGE.Text img, "Hello", 100, 100, font: "Arial", size: 24, color: RGB(0, 0, 0)

' Resize/Crop
LET thumb = IMAGE.Resize(photo, 150, 150, mode: "crop")
LET rotated = IMAGE.Rotate(photo, 90)

' Save image
IMAGE.Save img, "output.png", quality: 90
IMAGE.Save img, "output.jpg", format: "JPEG", quality: 85

' Output directly to browser
IMAGE.Output img, format: "PNG"
```

#### 8.2 Image Manipulation
```basic
' Apply filters
IMAGE.Blur img, radius: 5
IMAGE.Sharpen img
IMAGE.Grayscale img
IMAGE.Contrast img, 20
IMAGE.Brightness img, 10

' Watermark
IMAGE.Watermark photo, "logo.png", position: "bottom-right", opacity: 0.7

' Get info
LET width% = IMAGE.Width(photo)
LET height% = IMAGE.Height(photo)
LET mime$ = IMAGE.MimeType(photo)
```

---

### 9. Configuration & Deployment

#### 9.1 Configuration File (webbasics.ini)
```ini
[General]
ScriptDir=/var/www/webbasic
TempDir=/tmp/webbasic
MaxExecutionTime=30
MaxMemory=128M
MaxLoops=10000
StrictMode=1

[Database]
DefaultDriver=sqlite
SQLitePath=/var/www/data/app.db
MySQLHost=localhost
MySQLPort=3306
MySQLDatabase=myapp
MySQLUser=dbuser
MySQLPasswordEnv=DB_PASSWORD
PoolSize=10

[Upload]
MaxFileSize=10M
AllowedExtensions=jpg,png,gif,pdf,doc,docx
UploadDir=/var/www/uploads
SanitizeFilenames=1

[Session]
Enabled=1
Lifetime=3600
CookieName=WBSESSION
CookieSecure=1
CookieHTTPOnly=1

[Security]
CSRFProtection=1
XSSProtection=1
AllowRemoteInclude=0
DisabledFunctions=EXEC,SYSTEM,SHELL

[Email]
SMTPHost=smtp.example.com
SMTPPort=587
SMTPUser=smtp_user
SMTPPasswordEnv=SMTP_PASSWORD
UseTLS=1
DefaultFrom=noreply@example.com

[Logging]
Enabled=1
LogFile=/var/log/webbasic/error.log
LogLevel=WARNING
LogQueries=0
```

#### 9.2 Environment Detection
```basic
' Detect OS
SELECT CASE OSTYPE$
    CASE "Windows"
        ' Windows-specific code
    CASE "Linux"
        ' Linux-specific code
    CASE "Darwin"
        ' macOS-specific code
END SELECT

' Detect runtime mode
IF RUNTIME.IsCLI() THEN
    ' Running from command line
ELSE
    ' Running as web script
END IF

' Get script information
PRINT __FILE__      ' Current file path
PRINT __LINE__      ' Current line number
PRINT __VERSION__   ' WebBasic version
```

---

### 10. Command Line Interface

#### 10.1 CLI Execution
```bash
# Run script
webbasic script.bas

# Run with arguments
webbasic script.bas --user=john --verbose

# Interactive mode
webbasic --interactive

# Check syntax
webbasic --check script.bas

# Run built-in server
webbasic --server --port=8080 --root=/var/www
```

#### 10.2 CLI Commands in Script
```basic
' Get command line arguments
LET args() = COMMAND.Args()
FOREACH arg IN args()
    PRINT arg
NEXT

' Get specific argument
LET username$ = COMMAND.Arg("user")
LET verbose = COMMAND.Flag("verbose")

' Exit with code
COMMAND.Exit(0)  ' Success
COMMAND.Exit(1)  ' Error

' Output to console
CONSOLE.PRINT "Message"
CONSOLE.ERROR "Error message"
CONSOLE.WARN "Warning"
```

---

### 11. Error Handling & Debugging

#### 11.1 Error Types
```basic
' Built-in exception classes
CLASS Exception
    PROPERTY message AS STRING
    PROPERTY code AS INTEGER
    PROPERTY file AS STRING
    PROPERTY line AS INTEGER
    PROPERTY stackTrace AS STRING
END CLASS

CLASS DBException EXTENDS Exception
END CLASS

CLASS HTTPException EXTENDS Exception
    PROPERTY statusCode AS INTEGER
END CLASS

CLASS ValidationException EXTENDS Exception
    PROPERTY errors AS ARRAY
END CLASS
```

#### 11.2 Debugging Tools
```basic
' Dump variable
DEBUG.Dump(my_variable)

' Stack trace
PRINT DEBUG.StackTrace()

' Performance timing
DEBUG.StartTimer("database_query")
' ... database operations ...
LET elapsed# = DEBUG.StopTimer("database_query")
PRINT "Query took "; elapsed#; " ms"

' Memory usage
LET mem# = DEBUG.MemoryUsage()
PRINT "Memory: "; mem#; " MB"

' Log levels
DEBUG.Info("Information message")
DEBUG.Warn("Warning message")
DEBUG.Error("Error message")
DEBUG.Fatal("Fatal error")
```

#### 11.3 Custom Error Pages
```basic
' Set custom error handler
ERROR.Handler FUNCTION(err AS Exception)
    LOG.Error(err.message$)
    
    SELECT CASE err.code
        CASE 404
            TEMPLATE "errors/404.html"
        CASE 500
            TEMPLATE "errors/500.html"
        CASE ELSE
            TEMPLATE "errors/generic.html"
    END SELECT
END FUNCTION

' Trigger error
ERROR.Raise 404, "Page not found"
```

---

### 12. Modules & Namespaces

#### 12.1 Namespaces
```basic
NAMESPACE Utils
    FUNCTION Slugify(text$ AS STRING) AS STRING
        ' Implementation
    END FUNCTION
    
    FUNCTION RandomString(length% AS INTEGER) AS STRING
        ' Implementation
    END FUNCTION
END NAMESPACE

' Usage
PRINT Utils.Slugify("Hello World!")
```

#### 12.2 Import/Include
```basic
' Include file
INCLUDE "library.bas"
INCLUDE "/path/to/helper.bas"

' Import namespace
IMPORT Utils
IMPORT Database.Models.User AS UserModel

' Conditional include
IF DEBUG_MODE THEN
    INCLUDE "debug_tools.bas"
END IF
```

#### 12.3 Package Management (Future)
```basic
' Install package (via CLI)
' webbasic install validation-lib

' Use in script
REQUIRE "validation-lib" VERSION ">=1.0.0"
IMPORT Validation
```

---

### 13. Example Applications

#### 13.1 Simple Login System
```basic
OPTION STRICT
OPTION TYPECHECK

INCLUDE "config.bas"
IMPORT Models.User

SESSION.Start()

' Handle form submission
IF REQUEST.Method$ = "POST" THEN
    LET email$ = REQUEST.Post$("email")
    LET password$ = REQUEST.Post$("password")
    
    TRY
        ' Validate input
        IF NOT VALIDATE.Email(email$) THEN
            ERROR.Raise 400, "Invalid email format"
        END IF
        
        ' Find user
        LET user AS User = User.FindByEmail(email$)
        
        IF user IS NULL THEN
            ERROR.Raise 401, "Invalid credentials"
        END IF
        
        ' Verify password
        IF NOT PASSWORD.Verify(password$, user.password_hash$) THEN
            ERROR.Raise 401, "Invalid credentials"
        END IF
        
        ' Set session
        SESSION.Set "user_id", user.id%
        SESSION.Set "logged_in", TRUE
        
        ' Redirect to dashboard
        RESPONSE.Redirect "/dashboard.bas"
        
    CATCH err AS Exception
        SESSION.Flash "error", err.message$
        RESPONSE.Redirect "/login.bas"
    END TRY
END IF

' Display login form
TEMPLATE "login.html" WITH {
    error: SESSION.FlashGet("error"),
    email: REQUEST.Post$("email", default: "")
}
```

#### 13.2 REST API Endpoint
```basic
OPTION STRICT

RESPONSE.SetHeader "Content-Type", "application/json"

DB.Connect "sqlite", "api.db"

SELECT CASE REQUEST.Method$
    CASE "GET"
        ' List all users
        DB.Table("users") _
            .Select("id", "name", "email", "created_at") _
            .OrderBy("created_at", "DESC") _
            .Execute(users)
        
        RESPONSE.JSON({
            success: TRUE,
            count: ARRAY_LENGTH(users),
            data: users
        })
    
    CASE "POST"
        ' Create new user
        LET data = REQUEST.JSON()
        
        ' Validate
        IF NOT VALIDATE.Required(data.name) OR NOT VALIDATE.Email(data.email) THEN
            RESPONSE.Status = 400
            RESPONSE.JSON({
                success: FALSE,
                error: "Invalid input data"
            })
            END
        END IF
        
        ' Insert
        TRY
            DB.Table("users") _
                .Insert({
                    name: data.name,
                    email: data.email,
                    password_hash: PASSWORD.Hash(data.password),
                    created_at: NOW()
                })
            
            LET new_id% = DB.LastInsertID()
            
            RESPONSE.Status = 201
            RESPONSE.JSON({
                success: TRUE,
                id: new_id,
                message: "User created successfully"
            })
            
        CATCH err AS DBException
            RESPONSE.Status = 500
            RESPONSE.JSON({
                success: FALSE,
                error: err.message$
            })
        END TRY
    
    CASE ELSE
        RESPONSE.Status = 405
        RESPONSE.JSON({
            success: FALSE,
            error: "Method not allowed"
        })
END SELECT
```

#### 13.3 Product Catalog with Search
```basic
OPTION STRICT

DB.Connect "mysql", _
    host: ENV.GetSecure("DB_HOST"), _
    database: "shop", _
    user: ENV.GetSecure("DB_USER"), _
    password: ENV.GetSecure("DB_PASSWORD")

' Get search parameters
LET search$ = REQUEST.Get$("q", default: "")
LET category$ = REQUEST.Get$("category", default: "")
LET page% = REQUEST.Get$("page", default: 1)
LET per_page% = 20

' Build query
LET query = DB.Table("products") _
    .Select("id", "name", "description", "price", "image_url", "category") _
    .Where("active", "=", 1)

IF search$ <> "" THEN
    query.Where("name", "LIKE", "%" + search$ + "%") _
         .OrWhere("description", "LIKE", "%" + search$ + "%")
END IF

IF category$ <> "" THEN
    query.Where("category", "=", category$)
END IF

' Pagination
LET total_count% = query.Count()
LET total_pages% = CEIL(total_count# / per_page#)

LET products() = query _
    .OrderBy("name", "ASC") _
    .Limit(per_page%) _
    .Offset((page% - 1) * per_page%) _
    .Execute()

' Render template
TEMPLATE "catalog.html" WITH {
    products: products,
    search: search$,
    category: category$,
    pagination: {
        current: page%,
        total: total_pages%,
        count: total_count%
    }
}
```

---

### 14. Implementation Notes

#### 14.1 Lexer Requirements
- Case-insensitive keywords
- Support for line continuation with `_`
- Handle both single quotes `'` and REM for comments
- Recognize type suffixes ($, %, #, @)
- Template syntax `{{ }}` parsing
- String interpolation `${variable}`

#### 14.2 Parser Requirements
- Operator precedence (math, comparison, logical)
- Expression evaluation
- Statement vs expression distinction
- Block structure (IF/ENDIF, etc.)
- Function call parsing with named parameters
- Object literal parsing `{key: value}`

#### 14.3 Runtime Requirements
- Symbol table management (global, local, namespace)
- Type coercion and checking
- Memory management for arrays/objects
- Garbage collection
- Exception stack unwinding
- Context switching for async operations (future)

#### 14.4 Security Considerations
- All database queries must use prepared statements
- Automatic XSS escaping in output (configurable)
- CSRF token validation for state-changing operations
- File upload validation (type, size, name sanitization)
- Environment variable access control
- Disabled dangerous functions by default
- Resource limits (execution time, memory, loops)

#### 14.5 Performance Optimizations
- Bytecode compilation option
- Query result caching
- Template compilation and caching
- Connection pooling for databases
- OPcache-like bytecode caching
- Lazy loading for large objects

---

### 15. Version History

**v2.0 (Current)**
- Added full database support (SQLite/MySQL)
- Added ORM-lite functionality
- Added modern control structures (TRY/CATCH, FOREACH)
- Added namespaces and modules
- Enhanced security features (CSRF, password hashing)
- Added HTTP client
- Improved template engine
- Added JSON native support

**v1.0 (Legacy WebBasic)**
- Original specification from DDG Inc.
- Basic CGI integration
- Simple file operations
- Limited function library

---

This specification provides a complete foundation for building modern web applications with database integration while maintaining the simplicity and ease-of-use that made the original WebBasic appealing for rapid web development.
