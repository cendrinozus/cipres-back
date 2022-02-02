import uuid
import datetime

from app.main import db
#from app.main import parametreHorsJeux
from app.main.models.boite import Boite


def save_new_boite(data):
    boite = Boite.query.filter_by(email=data['email']).first()
    if not boite:
        new_boite = Boite(
            public_id=str(uuid.uuid4()),
            email=data['email'],
            boitename=data['boitename'],
            password=data['password'],
            registered_on=datetime.datetime.utcnow()
        )
        save_changes(new_boite)
        response_object = {
            'status': 'success',
            'message': 'Successfully registered.'
        }
        return response_object, 201
    else:
        response_object = {
            'status': 'fail',
            'message': 'Boite already exists. Please Log in.',
        }
        return response_object, 409


def get_all_boites():
    return Boite.query.all()


def get_a_boite(public_id):
    return Boite.query.filter_by(public_id=public_id).first()


def save_changes(data):
    db.session.add(data)
    db.session.commit()