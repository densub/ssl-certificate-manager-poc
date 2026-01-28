from app import create_app

app = create_app()

if __name__ == '__main__':
    print("Starting SSL Certificate Manager API...")
    print("API will be available at: http://localhost:5001")
    print("Health check: http://localhost:5001/api/health")
    # Use use_reloader=False to avoid watchdog compatibility issues
    app.run(debug=True, host='0.0.0.0', port=5001, use_reloader=False)
