"""
Test target service for deterministic vulnerability testing.
This service exposes controlled vulnerabilities for testing purposes.
"""
from flask import Flask, Response, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app, origins="*")  # Permissive CORS for testing


@app.route("/")
def index():
    """Root endpoint"""
    return jsonify({
        "message": "Test Target Service",
        "version": "1.0.0",
        "endpoints": [
            "/",
            "/missing-headers",
            "/cors-permissive",
            "/reflection",
            "/verbose-error",
            "/directory-listing"
        ]
    })


@app.route("/health")
def health():
    """Health check endpoint"""
    return jsonify({"status": "healthy"})


@app.route("/missing-headers")
def missing_headers():
    """Endpoint missing security headers"""
    response = Response("Missing security headers")
    # Intentionally missing: X-Frame-Options, X-Content-Type-Options, etc.
    return response


@app.route("/cors-permissive")
def cors_permissive():
    """Endpoint with permissive CORS"""
    response = Response("Permissive CORS")
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "*"
    return response


@app.route("/reflection")
def reflection():
    """Endpoint that reflects user input (for XSS/reflection testing)"""
    from flask import request
    user_input = request.args.get("q", "")
    return f"<html><body>You searched for: {user_input}</body></html>"


@app.route("/verbose-error")
def verbose_error():
    """Endpoint that returns verbose error messages"""
    raise ValueError("Detailed error: Database connection failed at 127.0.0.1:5432 with user 'admin' and password 'secret123'")


@app.route("/directory-listing")
def directory_listing():
    """Endpoint that simulates directory listing"""
    return """
    <html>
    <head><title>Index of /</title></head>
    <body>
    <h1>Index of /</h1>
    <pre>
    <a href="file1.txt">file1.txt</a>
    <a href="file2.txt">file2.txt</a>
    <a href="secret.txt">secret.txt</a>
    </pre>
    </body>
    </html>
    """


@app.route("/robots.txt")
def robots():
    """Robots.txt file"""
    return """User-agent: *
Disallow: /admin/
Disallow: /private/
"""


@app.route("/security.txt")
def security():
    """Security.txt file"""
    return """Contact: security@example.com
Expires: 2025-12-31T23:59:59.000Z
"""


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=False)

