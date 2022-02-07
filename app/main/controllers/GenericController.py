from flask import request

from app.main.services import GenericService

from flask import Blueprint

routeg = Blueprint(name='api',import_name=__name__,url_prefix='/gedcipres/generic')



@routeg.route('/ajouter', methods=['POST','GET'])
def ajouter():
    print("**************111111111111111")
    print(request.form)
    print("**************")
    return GenericService.save_new(request.form)

@routeg.route('/modifier', methods=['POST','GET'])
def modifier():
    return GenericService.save_new(request.form)

@routeg.route('/supprimer', methods=['POST','GET'])
def supprimer():
    return GenericService.delete(request.form)

@routeg.route('/getMenu')
def getMenu():
    return GenericService.get_menu(request.args)

@routeg.route('/resetElement')
def resetElement():
    return GenericService.reset_element(request.args)

@routeg.route('/ajouterElements')
def ajouterElements():
    return GenericService.ajouter_elements(request.args)

@routeg.route('/retirerElements')
def retirerElements():
    return GenericService.retirer_elements(request.args)

@routeg.route('/lister')
def lister():
    return GenericService.get_all(request.args)

@routeg.route('/getElements')
def getElements():
    return GenericService.get_elements(request.args)

@routeg.route('/getDroitsGroupe')
def getDroitsGroupe():
    return GenericService.get_droits_groupe(request.args)


@routeg.route('/getGroupesDroit')
def getGroupesDroit():
    return GenericService.get_groupes_droit(request.args)

@routeg.route('/getDroitsUtilisateur')
def getDroitsUtilisateur():
    return GenericService.get_droits_utilisateur(request.args)

@routeg.route('/getAllCodesDroits')
def getAllCodesDroits():
    return GenericService.get_all_codes_droits()

@routeg.route('/getAutresElements')
def getAutresElements():
    return GenericService.get_autres_elements(request.args)
    
@routeg.route('/getElement')
def getElement():
    params=request.args
    return GenericService.get_element(params)

@routeg.route('/getTotal')
def getTotal():
    return GenericService.get_total_count(request.args)

@routeg.route('/sauvegarderBaseDeDonnees',methods=['POST','GET'])
def sauvegarderBaseDeDonnees():
    return GenericService.sauvegarder_base_de_donnees(request.args)

