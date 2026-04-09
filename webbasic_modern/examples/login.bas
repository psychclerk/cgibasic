' Example WebBasic Application - User Login System
' Save as login.bas

' Initialize database
DB.CONNECT "sqlite"

' Create users table if not exists
DB.EXECUTE "CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT, password TEXT, email TEXT)"

' Handle form submission
IF REQUEST_METHOD = "POST" THEN
    username = request_data("username")
    password = request_data("password")
    
    ' Validate input
    VALIDATE.INPUT username, "text", 3, 50
    IF NOT VALID THEN
        PRINT "<p>Error: " + ERROR_MESSAGE + "</p>"
    ELSE
        ' Query user from database
        DB.QUERY "SELECT * FROM users WHERE username = ?", username
        
        IF LEN(ROWS) > 0 THEN
            user = ROWS(0)
            
            ' Verify password (in real app, use hashed passwords)
            IF user("password") = password THEN
                ' Set session variables
                SESSION.SET "user_id", user("id")
                SESSION.SET "username", user("username")
                SESSION.SAVE
                
                ' Redirect to dashboard
                REDIRECT "dashboard.bas"
            ELSE
                error_message = "Invalid password"
            END IF
        ELSE
            error_message = "User not found"
        END IF
    END IF
END IF

' Output HTML
HEADER "Content-Type: text/html"
PRINT "<!DOCTYPE html>"
PRINT "<html><head><title>Login</title></head><body>"
PRINT "<h1>Login</h1>"

IF error_message <> "" THEN
    PRINT "<p style='color:red'>" + error_message + "</p>"
END IF

' Generate CSRF token
csrf_token = Security.generate_csrf_token()
SESSION.SET "_csrf_token", csrf_token

PRINT "<form method='POST'>"
PRINT "  <input type='hidden' name='csrf_token' value='" + csrf_token + "'>"
PRINT "  <label>Username:</label><br>"
PRINT "  <input type='text' name='username' required><br><br>"
PRINT "  <label>Password:</label><br>"
PRINT "  <input type='password' name='password' required><br><br>"
PRINT "  <button type='submit'>Login</button>"
PRINT "</form>"

PRINT "<p>Don't have an account? <a href='register.bas'>Register here</a></p>"
PRINT "</body></html>"
