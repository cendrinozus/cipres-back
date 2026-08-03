from flask import Blueprint, current_app,request
from ..config import Config
from app.main.services import GedService 


routeged = Blueprint(name='routeged',import_name=__name__,url_prefix=str(Config.ROUTE_PREFIX)+'/ged')

#routeged = Blueprint(name='routeged',import_name=__name__,url_prefix='/gedcipres/ged')  #developpement
#routeged = Blueprint(name='routeged',import_name=__name__,url_prefix='/ged')  #deploiement

@routeged.route('/getCompartimentsMeuble')
def CompartimentsMeuble():
    return GedService.getCompartimentsMeuble(request.args)


@routeged.route('/enregistrerDocuments',methods=['POST','GET'])
def enregistrerDocument():
    return GedService.save_document(request)

@routeged.route('/modifierDocument',methods=['POST','GET'])
def modifierDocument():
    return GedService.UpdateDocument(request)

@routeged.route('/changerConteneurDocuments',methods=['POST','GET'])
def changerConteneurDocuments():
    return GedService.UpdateConteneurDocument(request)

@routeged.route('/reorganiserCompartiments')
def reorganiserCompartiments():
    return GedService.reorganiser_compartiments(request.args)

@routeged.route('/extraireMotsClesDocument',methods=['POST','GET'])
def extraireMotsCles():
    return GedService.extraire_mots_cles(request.args)

@routeged.route('/telechargerDocument')
def telechargerDocument():
    return GedService.Download_document(request.args)

@routeged.route('/telechargerPiecesComptables')
def telechargerPiecesComptables():
    return GedService.Download_PieceComptable(request.args)

@routeged.route('/telechargerDecision')
def telechargerDecision():
    return GedService.Download_Decision(request.args)

@routeged.route('/telechargerPieceJointe')
def telechargerPieceJointe():
    return GedService.Download_Piece_jointe(request.args)

@routeged.route('/telechargerEtatFinancier')
def telechargerEtatFinancier():
    return GedService.Download_etat_financier(request.args)

@routeged.route('/telechargerCourrier',methods=['POST','GET'])
def telechargerCourrier():
    return GedService.DownloadCourrier(request.form)

@routeged.route('/telechargerLeCourrier')
def telechargerLeCourrier():
    return GedService.DownloadLeCourrier(request.args)



@routeged.route('/getCompartimentsNonPleins')
def getCompartimentsNonPleins():
    return GedService.get_compartiments_non_pleins()

@routeged.route('/alerterUtilisateursDocument')
def envoyerMail():
    return GedService.SendMail(request.args)

@routeged.route('/getInfosConteneur')
def InfosConteneur():
    return GedService.getInfosConteneur(request.args)

@routeged.route('/getInfosCconteneur')
def InfosCconteneur():
    return GedService.getInfosCconteneur(request.args)

@routeged.route('/genererQRCodeConteneur')
def genererQRCodeConteneur():
    return GedService.QRCode(request.args)

@routeged.route('/telechargerQrcode')
def telechargerQRCodeConteneur():
    return GedService.DownloadQRCode(request.args)

@routeged.route('/telechargerAide')
def telechargerAide():
    return GedService.AidesDocument(request.args)

@routeged.route('/reprise')
def enregistrerDocumentExistant():
    return GedService.reprise_document_existant(request.args)

@routeged.route('/repondreDemandeDocument',methods=['POST','GET'])
def demandeDocument():
    return GedService.RequestDocument(request.args)

@routeged.route('/receptionDocument',methods=['POST','GET'])
def receptionDocument():
    return GedService.ReceiveDocument(request.args)

@routeged.route('/retourDocument',methods=['POST','GET'])
def retourDocument():
    return GedService.ReturnDocument(request.args)

@routeged.route('/joindrePieceAuDocument',methods=['POST','GET'])
def addPJ():
    return GedService.add_piece_jointe(request)

@routeged.route('/integrerLotDocuments',methods=['POST','GET'])
def integrerLotDocuments():
    return GedService.reprise_document_par_lot(request)

@routeged.route('/LotQrCode',methods=['POST','GET'])
def getLotQRCode():
    return GedService.QRCodeParLot()

@routeged.route('/ajouterCourrierNumerique',methods=['POST','GET'])
def ajouterCourrierNumerique():
    return GedService.addCourrierNumerique(request)

@routeged.route('/listerDocumentsParSousType',methods=['POST','GET'])
def listerDocumentsParSousType():
    return GedService.lister_documents_sousType(request.args)

@routeged.route('/getPlanDeClassement')
def getPlanDeClassement():
    return GedService.get_plan_classement(request.args)

@routeged.route('/getLePlanDeClassement')
def getLePlanDeClassement():
    return GedService.get_le_plan_classementReact(request.args)

@routeged.route('/getPlanDeClassementExcel')
def getPlanDeClassementExcel():
    return GedService.generate_plan_classement_excel(request.args)


@routeged.route('/reconditionnerDocuments',methods=['POST','GET'])
def reconditionnerDocuments():
    return GedService.reconditionner_documents(request.form)

@routeged.route('/detruireConteneur',methods=['POST','GET'])
def detruireConteneur():
    return GedService.deleteConteneur(request.args)