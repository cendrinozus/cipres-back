from flask import current_app, request
#from flask_restx import Resource
from ..config import Config

from app.main.services.authentification_service import Auth

from flask import Blueprint
routeauth = Blueprint(name='apiauth',import_name=__name__,url_prefix=str(Config.ROUTE_PREFIX)+'/generic')

@routeauth.route('/authentifier',methods=['POST'])
def authentifier():
    return Auth.login(request.form)


@routeauth.route('/logout')
def logout():
    # Recupérer un jeton
    auth_header = request.headers.get('Authorization')
    return Auth.logout(data=auth_header)