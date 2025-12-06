from app import create_app

app = create_app()

if __name__ == '__main__':
    # For development, you can run this script directly.
    # For production, you would use a WSGI server like Gunicorn or uWSGI.
    app.run(debug=True)
