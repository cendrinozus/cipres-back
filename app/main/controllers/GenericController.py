from flask import current_app, request

from app.main.services import GenericService

from flask import Blueprint

from ..config import Config

routeg = Blueprint(name='api',import_name=__name__,url_prefix=str(Config.ROUTE_PREFIX)+'/generic')

#routeg = Blueprint(name='api',import_name=__name__,url_prefix='/gedcipres/generic') #developpement
#routeg = Blueprint(name='api',import_name=__name__,url_prefix='/generic') #deploiement


@routeg.route('/ajouter', methods=['POST','GET'])
def ajouter():
    return GenericService.save_new(request.form)

@routeg.route('/modifier', methods=['POST','GET'])
def modifier():
    return GenericService.save_update(request.form)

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

@routeg.route('/listerOr')
def listerOr():
    return GenericService.listerOr(request.args)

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

@routeg.route('/getUtilisateursDroit')
def getUtilisateursDroit():
    return GenericService.get_utilisateurs_droit(request.args)

@routeg.route('/getAllCodesDroits')
def getAllCodesDroits():
    return GenericService.get_all_codes_droits()

@routeg.route('/getAutresElements')
def getAutresElements():
    return GenericService.get_autres_elements(request.args)
    
@routeg.route('/getElement')
def getElement():
    return GenericService.get_element(request.args)

@routeg.route('/getTotal')
def getTotal():
    return GenericService.get_total_count(request.args)

@routeg.route('/sauvegarderBaseDeDonnees',methods=['POST','GET'])
def sauvegarderBaseDeDonnees():
    return GenericService.sauvegarder_base_de_donnees(request.args,all=True)

@routeg.route('/sauvegarderLog',methods=['POST','GET'])
def sauvegarderLogs():
    return GenericService.sauvegarder_base_de_donnees(request.args,all=False)

@routeg.route('/reinitialiserMdpUtilisateur',methods=['POST'])
def reinitialiserMDP():
    return GenericService.reinitialiser_MDP_utilisateur(request.form)

@routeg.route('/getCollaborateursDirects')
def getCollaborateursDirects():
    return GenericService.get_collabo_groupeCollabo(request.args,False)

@routeg.route('/getGroupesCollaborateurs')
def getGroupesCollaborateurs():
    return GenericService.get_collabo_groupeCollabo(request.args,True)

@routeg.route('/getIdUtilisateur')
def getIdUtilisateur():
    return GenericService.get_id_utilisateur(request.args)

@routeg.route('/infosDroitUtilisateur')
def infosDroitUtilisateur():
    return GenericService.retrieveDrois_profils_user()

