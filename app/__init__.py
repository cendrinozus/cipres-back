"""from flask_restx import Api

from flask import Blueprint

from app.main.controllers.generic_utilisateur_controller import api as user_ns

from app.main.controllers.authentification_controller import api as auth_ns

from app.main.controllers.generic_controller import api as generic_ns

blueprint = Blueprint('api', __name__)

api = Api(blueprint,
    title='API REST GED CIPRES',
    version='1.0',
    description='Web service pour GED CIPRES'
)

api.add_namespace(user_ns, path='/gedcipres/generic/user')
api.add_namespace(auth_ns,path='/gedcipres/generic')
api.add_namespace(generic_ns, path='/gedcipres/generic')"""
