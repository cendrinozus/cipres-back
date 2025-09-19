from flask import current_app, request

from app.main.services import GefService

from flask import Blueprint

from ..config import Config

routegef = Blueprint(name='routegef',import_name=__name__,url_prefix=str(Config.ROUTE_PREFIX)+'/gef')



@routegef.route('/ajouterEtatFinancier',methods=['POST','GET'])
def ajouterEtatFinancier():
    return GefService.save_etatFinancier(request.form)

@routegef.route('/importerBalance',methods=['POST','GET'])
def importerBalance():
    return GefService.importer_balance(request)

@routegef.route('/affecterSousRubriquesAuxComptes',methods=['POST','GET'])
def affecterSousRubriquesAuxComptes():
    return GefService.affecter_sousRubriques_comptes(request.form)

@routegef.route('/affecterSousRubriquesAuxPostes',methods=['POST','GET'])
def affecterSousRubriquesAuxPostes():
    return GefService.affecter_sousRubriques_comptes(request.form)

@routegef.route('/modifierBalance',methods=['POST','GET'])
def modifierBalance():
    return GefService.modifier_balance(request.form)

@routegef.route('/importerComptes',methods=['POST','GET'])
def importerComptes():
    return GefService.importer_compte(request)

@routegef.route('/updateCompte',methods=['POST','GET'])
def updateCompte():
    return GefService.update_compte(request)

@routegef.route('/importerEtatFinancier',methods=['POST','GET'])
def importerEtatFinancier():
    return GefService.importer_etat(request)

@routegef.route('/importerPostes',methods=['POST','GET'])
def importerPoste():
    return GefService.importer_poste(request)



