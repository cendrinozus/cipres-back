from flask import Blueprint,request

from app.main.services import GedService  

routeged = Blueprint(name='routeged',import_name=__name__,url_prefix='/gedcipres/ged')

@routeged.route('/getCompartimentsMeuble')
def CompartimentsMeuble():
    return GedService.getCompartimentsMeuble(request.args)


@routeged.route('/enregistrerDocuments',methods=['POST','GET'])
def enregistrerDocument():
    return GedService.saveDocument(request)

@routeged.route('/modifierDocument',methods=['POST','GET'])
def modifierDocument():
    return GedService.UpdateDocument(request)

@routeged.route('/telechargerDocument')
def telecharger():
    return GedService.Download(request.args)

@routeged.route('/getCompartimentsNonPleins')
def getCompartimentsNonPleins():
    return GedService.get_compartiments_non_pleins()

@routeged.route('/alerterUtilisateursDocument')
def envoyerMail():
    return GedService.SendMail(request.args.get("id"),"","",True)

@routeged.route('/getInfosConteneur')
def InfosConteneur():
    return GedService.getInfosConteneur(request.args)
