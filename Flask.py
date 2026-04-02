import os
from flask import Flask, request, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from werkzeug.utils import secure_filename

app = Flask(__name__)
CORS(app)

# Configure SQLite Database
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'pigs.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Upload folder configuration
UPLOAD_FOLDER = os.path.join(basedir, 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Initialize DB
db = SQLAlchemy(app)

# Model
class Pig(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    pig_name = db.Column(db.String(100), nullable=False)
    pig_id = db.Column(db.String(100), unique=True, nullable=False)
    dob = db.Column(db.String(50), nullable=False)
    farm_name = db.Column(db.String(150), nullable=False)
    farm_address = db.Column(db.String(250), nullable=False)
    vaccinated = db.Column(db.Boolean, default=False)
    vaccine_date = db.Column(db.String(50))
    breed = db.Column(db.String(100), nullable=False)
    image = db.Column(db.String(250), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'pig_name': self.pig_name,
            'pig_id': self.pig_id,
            'dob': self.dob,
            'farm_name': self.farm_name,
            'farm_address': self.farm_address,
            'vaccinated': self.vaccinated,
            'vaccine_date': self.vaccine_date,
            'breed': self.breed,
            'image': f"/uploads/{self.image}" if self.image else None
        }

# Create DB
with app.app_context():
    db.create_all()

# Upload API
@app.route('/upload', methods=['POST'])
def upload_pig():
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image provided'}), 400

        image_file = request.files['image']

        pig_name = request.form.get('pig_name')
        pig_id = request.form.get('pig_id')
        dob = request.form.get('dob')
        farm_name = request.form.get('farm_name')
        farm_address = request.form.get('farm_address')
        vaccinated = request.form.get('vaccinated', 'false').lower() in ['true', '1']
        vaccine_date = request.form.get('vaccine_date')
        breed = request.form.get('breed')

        if not all([pig_name, pig_id, dob, farm_name, farm_address, breed]):
            return jsonify({'error': 'Missing fields'}), 400

        if Pig.query.filter_by(pig_id=pig_id).first():
            return jsonify({'error': 'Pig already exists'}), 409

        filename = secure_filename(image_file.filename)
        unique_filename = f"{pig_id}_{filename}"
        image_file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_filename))

        new_pig = Pig(
            pig_name=pig_name,
            pig_id=pig_id,
            dob=dob,
            farm_name=farm_name,
            farm_address=farm_address,
            vaccinated=vaccinated,
            vaccine_date=vaccine_date,
            breed=breed,
            image=unique_filename
        )

        db.session.add(new_pig)
        db.session.commit()

        return jsonify({'message': 'Success', 'pig': new_pig.to_dict()}), 201

    except Exception as e:
        return jsonify({'error': str(e)}), 500


# Get all pigs
@app.route('/pigs', methods=['GET'])
def get_pigs():
    pigs = Pig.query.all()
    return jsonify([p.to_dict() for p in pigs])


# Serve images
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)
