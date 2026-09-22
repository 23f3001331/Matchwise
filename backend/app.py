from flask import Flask
from models import db

def create_app():
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///matchwise.db'
    app.config['SECRET_KEY'] = 'dev-secret-change-later'

    db.init_app(app)

    with app.app_context():
        db.create_all()

    @app.route('/')
    def home():
        return {'status': 'MatchWise API running'}

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)