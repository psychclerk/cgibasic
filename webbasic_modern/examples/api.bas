' Example WebBasic Application - REST API Endpoint
' Save as api.bas

' Set JSON content type
HEADER "Content-Type: application/json"

' Initialize database
DB.CONNECT "sqlite"

' Create products table if not exists
DB.EXECUTE "CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY, name TEXT, price REAL, description TEXT)"

' Handle different HTTP methods
SELECT CASE REQUEST_METHOD
    CASE "GET"
        ' Get all products or single product by ID
        id = request_data("id")
        
        IF id <> "" THEN
            DB.QUERY "SELECT * FROM products WHERE id = ?", VAL(id)
        ELSE
            ' Support pagination
            page = VAL(request_data("page"))
            IF page = 0 THEN page = 1
            limit = 10
            offset = (page - 1) * limit
            
            DB.QUERY "SELECT * FROM products LIMIT ? OFFSET ?", limit, offset
        END IF
        
        ' Convert to JSON
        JSON_DATA = ROWS
        JSON.STRINGIFY JSON_DATA
        response = JSON_STRING
        
        PRINT response
    
    CASE "POST"
        ' Create new product
        name = request_data("name")
        price = VAL(request_data("price"))
        description = request_data("description")
        
        ' Validate
        VALIDATE.INPUT name, "text", 1, 100
        IF NOT VALID THEN
            error_response = "{\"error\": \"" + ERROR_MESSAGE + "\"}"
            PRINT error_response
        ELSE
            DB.QUERY "INSERT INTO products (name, price, description) VALUES (?, ?, ?)", name, price, description
            new_id = RESULT
            
            ' Return created resource
            DB.QUERY "SELECT * FROM products WHERE id = ?", new_id
            product = ROWS(0)
            
            JSON_DATA = product
            JSON.STRINGIFY JSON_DATA
            PRINT JSON_STRING
        END IF
    
    CASE "PUT"
        ' Update product
        id = request_data("id")
        name = request_data("name")
        price = VAL(request_data("price"))
        description = request_data("description")
        
        IF id <> "" THEN
            DB.QUERY "UPDATE products SET name=?, price=?, description=? WHERE id=?", name, price, description, id
            rows_affected = RESULT
            
            IF rows_affected > 0 THEN
                DB.QUERY "SELECT * FROM products WHERE id = ?", id
                product = ROWS(0)
                
                JSON_DATA = product
                JSON.STRINGIFY JSON_DATA
                PRINT JSON_STRING
            ELSE
                PRINT "{\"error\": \"Product not found\"}"
            END IF
        ELSE
            PRINT "{\"error\": \"ID required\"}"
        END IF
    
    CASE "DELETE"
        ' Delete product
        id = request_data("id")
        
        IF id <> "" THEN
            DB.QUERY "DELETE FROM products WHERE id = ?", VAL(id)
            rows_affected = RESULT
            
            IF rows_affected > 0 THEN
                PRINT "{\"success\": true, \"message\": \"Product deleted\"}"
            ELSE
                PRINT "{\"error\": \"Product not found\"}"
            END IF
        ELSE
            PRINT "{\"error\": \"ID required\"}"
        END IF
    
    CASE ELSE
        PRINT "{\"error\": \"Method not allowed\"}"
END SELECT

DB.CLOSE
