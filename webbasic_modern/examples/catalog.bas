' Example WebBasic Application - Product Catalog with Search
' Save as catalog.bas

' Initialize database
DB.CONNECT "sqlite"

' Create and seed products table if not exists
DB.EXECUTE "CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY, name TEXT, price REAL, description TEXT, category TEXT)"

' Check if table is empty
DB.QUERY "SELECT COUNT(*) as count FROM products"
IF ROWS(0)("count") = 0 THEN
    ' Seed with sample data
    DB.EXECUTE "INSERT INTO products (name, price, description, category) VALUES ('Laptop', 999.99, 'High-performance laptop', 'Electronics')"
    DB.EXECUTE "INSERT INTO products (name, price, description, category) VALUES ('Mouse', 29.99, 'Wireless mouse', 'Electronics')"
    DB.EXECUTE "INSERT INTO products (name, price, description, category) VALUES ('Keyboard', 79.99, 'Mechanical keyboard', 'Electronics')"
    DB.EXECUTE "INSERT INTO products (name, price, description, category) VALUES ('Desk Chair', 199.99, 'Ergonomic office chair', 'Furniture')"
    DB.EXECUTE "INSERT INTO products (name, price, description, category) VALUES ('Monitor', 349.99, '27-inch 4K monitor', 'Electronics')"
END IF

' Handle search
search_query = request_data("q")
category = request_data("category")

' Build query with parameters
sql = "SELECT * FROM products WHERE 1=1"
params = []

IF search_query <> "" THEN
    sql = sql + " AND (name LIKE ? OR description LIKE ?)"
    params = params + ["%" + search_query + "%", "%" + search_query + "%"]
END IF

IF category <> "" THEN
    sql = sql + " AND category = ?"
    params = params + [category]
END IF

' Pagination
page = VAL(request_data("page"))
IF page = 0 THEN page = 1
limit = 5
offset = (page - 1) * limit

sql = sql + " LIMIT ? OFFSET ?"
params = params + [limit, offset]

' Execute query
DB.QUERY sql, params

products = ROWS

' Get total count for pagination
count_sql = "SELECT COUNT(*) as count FROM products WHERE 1=1"
count_params = []

IF search_query <> "" THEN
    count_sql = count_sql + " AND (name LIKE ? OR description LIKE ?)"
    count_params = count_params + ["%" + search_query + "%", "%" + search_query + "%"]
END IF

IF category <> "" THEN
    count_sql = count_sql + " AND category = ?"
    count_params = count_params + [category]
END IF

DB.QUERY count_sql, count_params
total_count = ROWS(0)("count")
total_pages = INT(total_count / limit)
IF total_count MOD limit > 0 THEN total_pages = total_pages + 1

' Output HTML
HEADER "Content-Type: text/html"

' Use template engine
template_str = "<!DOCTYPE html>" + CHR(10) + _
"<html><head><title>Product Catalog</title>" + CHR(10) + _
"<style>" + CHR(10) + _
"body { font-family: Arial, sans-serif; margin: 20px; }" + CHR(10) + _
".product { border: 1px solid #ddd; padding: 15px; margin: 10px 0; border-radius: 5px; }" + CHR(10) + _
".product h3 { margin-top: 0; color: #333; }" + CHR(10) + _
".price { color: #e74c3c; font-weight: bold; font-size: 1.2em; }" + CHR(10) + _
".search-form { margin-bottom: 20px; padding: 15px; background: #f5f5f5; border-radius: 5px; }" + CHR(10) + _
".pagination { margin-top: 20px; }" + CHR(10) + _
".pagination a { margin: 0 5px; padding: 5px 10px; border: 1px solid #ddd; text-decoration: none; }" + CHR(10) + _
".pagination a.active { background: #3498db; color: white; border-color: #3498db; }" + CHR(10) + _
"</style>" + CHR(10) + _
"</head><body>" + CHR(10) + _
"<h1>Product Catalog</h1>" + CHR(10) + _
"<div class='search-form'>" + CHR(10) + _
"<form method='GET'>" + CHR(10) + _
"  <input type='text' name='q' placeholder='Search products...' value='{{search_query}}'>" + CHR(10) + _
"  <select name='category'>" + CHR(10) + _
"    <option value=''>All Categories</option>" + CHR(10) + _
"    <option value='Electronics' {{selected_electronics}}>Electronics</option>" + CHR(10) + _
"    <option value='Furniture' {{selected_furniture}}>Furniture</option>" + CHR(10) + _
"  </select>" + CHR(10) + _
"  <button type='submit'>Search</button>" + CHR(10) + _
"</form>" + CHR(10) + _
"</div>" + CHR(10) + _
"<div class='products'>" + CHR(10) + _
"{% for product in products %}" + CHR(10) + _
"  <div class='product'>" + CHR(10) + _
"    <h3>{{product.name}}</h3>" + CHR(10) + _
"    <p class='price'>${{product.price}}</p>" + CHR(10) + _
"    <p>{{product.description}}</p>" + CHR(10) + _
"    <small>Category: {{product.category}}</small>" + CHR(10) + _
"  </div>" + CHR(10) + _
"{% endfor %}" + CHR(10) + _
"</div>" + CHR(10) + _
"<div class='pagination'>" + CHR(10) + _
"{% if page > 1 %}" + CHR(10) + _
"  <a href='?q={{search_query}}&category={{category}}&page={{page-1}}'>&laquo; Previous</a>" + CHR(10) + _
"{% endif %}" + CHR(10) + _
"Page {{page}} of {{total_pages}}" + CHR(10) + _
"{% if page < total_pages %}" + CHR(10) + _
"  <a href='?q={{search_query}}&category={{category}}&page={{page+1}}'>Next &raquo;</a>" + CHR(10) + _
"{% endif %}" + CHR(10) + _
"</div>" + CHR(10) + _
"</body></html>"

' Prepare context for template
context_products = products
context = {
    "search_query": search_query,
    "category": category,
    "products": context_products,
    "page": page,
    "total_pages": total_pages,
    "selected_electronics": IIF(category = "Electronics", "selected", ""),
    "selected_furniture": IIF(category = "Furniture", "selected", "")
}

' Render template
TEMPLATE.STRING template_str, context

DB.CLOSE
