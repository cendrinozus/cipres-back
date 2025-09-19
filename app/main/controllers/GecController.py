from flask import Blueprint,request
from ..config import Config
from app.main.services import GecService 


routegec = Blueprint(name='routegec',import_name=__name__,url_prefix=str(Config.ROUTE_PREFIX)+'/gec')



@routegec.route('/enregistrerCourrierArrivee',methods=['POST','GET'])
def enregistrerCourrierArriveeInterne():
    return GecService.save_courrier(request.form)

@routegec.route('/enregistrerCourrierDepart',methods=['POST','GET'])
def enregistrerCourrierDepart():
    return GecService.save_courrier(request.form)

@routegec.route('/modifierCourrierArrivee',methods=['POST','GET'])
def modifierCourrierArrivee():
    return GecService.update_courrier(request.form)

@routegec.route('/modifierCourrierDepart',methods=['POST','GET'])
def modifierCourrierDepart():
    return GecService.update_courrier(request.form)


@routegec.route('/annoterCourriers',methods=['POST','GET'])
def annoterCourriers():
    return GecService.setAnnotationCourrier(request.form)

@routegec.route('/commenterCourriers',methods=['POST','GET'])
def commenterCourriers():
    return GecService.set_Commenter_Courrier(request.form)

@routegec.route('/transfererCourriers')
def transfererCourriers():
    return GecService.setTransfererCourriers(request.args)

@routegec.route('/getMesCourriers')
def listerMesCourriers():
    return GecService.getMesCourriers(request.args)

@routegec.route('/getMesCourriersUrgent')
def getMesCourriersUrgent():
    return GecService.get_courrier_urgent(request.args)

@routegec.route('/getMesCourriersTraite')
def getMesCourriersTraite():
    return GecService.get_Courrier_traite(request.args)

@routegec.route('/getMesCourriersNonLu')
def getMesCourriersNonLu():
    return GecService.get_courrier_nonLu(request.args)
    
@routegec.route('/getConteneursBureau')
def getConteneursBureau():
    return GecService.conteneursBureau(request.args)

@routegec.route('/getMesCasiersNonPleins')
def getMesCasiersNonPleins():
    return GecService.conteneursNomPlein(request.args)

@routegec.route('/archiverCourriers',methods=['POST','GET'])
def archiverCourriers():
    return GecService.archiver_courrier(request.form)   

@routegec.route('/libererCourriers',methods=['POST','GET'])
def libererCourriers():
    return GecService.liberer_ourriers(request.form) 

@routegec.route('/recupererCourriers',methods=['POST','GET'])
def recupererCourriers():
    return GecService.recuperer_courriers(request.args) 

@routegec.route('/retirerCourriers',methods=['POST','GET'])
def retirerCourriers():
    return GecService.retirer_courriers(request.args) 


@routegec.route('/listerCourrierEnregistres')
def lister_Courrier_Enregistres():
    return GecService.listerCourrierEnregistres(request.args)

@routegec.route('/getContenuLotCourrier',methods=['POST','GET'])
def getContenuLotCourrier():
    return GecService.get_contenu_lot_ourrier(request.args) 

@routegec.route('/genererQrCodeLotCourrier',methods=['POST','GET'])
def genererQrCodeLotCourrier():
    return GecService.get_QrCode_lot_ourrier(request.args)


@routegec.route('/annulerTransfertCourrier',methods=['POST','GET'])
def annulerTransfertCourrier():
    return GecService.annuler_transfert_courrier(request.args) 

""" @routegec.route('/joindrePieceComplementaireAuCourrier',methods=['POST','GET'])
def joindrePieceComplementaireAuCourrier():
    return GecService.joindre_pieceComplementaire_Courrier(request) """

@routegec.route('/getMesStatsCourriers',methods=['POST','GET'])
def getMesStatsCourriers():
    return GecService.get_MesStats_Courriers(request.args) 




@routegec.route('/televerserPiecesJointes',methods=['POST','GET'])
def televerserPiecesJointes():
    return GecService.ajout_pieceJointes(request)

@routegec.route('/getCasiersArmoire')
def get_Casiers_Armoire():
    return GecService.getCasiersArmoire(request.args)

@routegec.route('/getCourrierChezQui')
def get_Courrier_ChezQui():
    return GecService.getCourrierChezQui(request.args)

@routegec.route('/getLesConcerneCourrier')
def getLesConcerneCourrier():
    return GecService.getConcernesCourrier(request.args)

@routegec.route('/cloturerCourriers',methods=['POST','GET'])
def cloturerCourriers():
    return GecService.getCloturerCourriers(request.form)

@routegec.route('/reactiverCourriers',methods=['POST','GET'])
def reactiverCourriers():
    return GecService.getReactiverCourriers(request.form)
    
@routegec.route('/getContenuCconteneur')
def getContenuCconteneur():
    return GecService.getContenu_cconteneur(request.args)

@routegec.route('/integrerLotCourriers',methods=['POST','GET'])
def integrerLotCourriers():
    return GecService.split_lot_file(request)

@routegec.route('/envoyerCourrierParMail',methods=['POST','GET'])
def envoyerCourrierParMail():
    return GecService.send_courrier(request.form)

@routegec.route('/getTotalMesInstancesCourriers')
def getTotalMesInstancesCourriers():
    return GecService.get_courrier_attente(request.args)

@routegec.route('/getMesInstancesCourriers')
def getMesInstancesCourriers():
    return GecService.get_mes_Instance_Courriers(request.args)

@routegec.route('/extraireCourrier',methods=['POST','GET'])
def extraireCourrier():
    return GecService.extraire_courrier(request.args)

@routegec.route('/getCourrierConfidentiel',methods=['POST','GET'])
def getCourrierConfidentiel():
    return GecService.courrier_confidentiel(request.args)

@routegec.route('/deleguerCourrier',methods=['POST','GET'])
def deleguerCourrier():
    return GecService.deleguer_ourriers(request.form) 

@routegec.route('/getQRCodeCourrier',methods=['POST','GET'])
def getQRCodeCourrier():
    return GecService.QRCodeCourrier(request.args) 

@routegec.route('/importerCourrierParQrcode',methods=['POST','GET'])
def importerCourrierParQrcode():
    return GecService.importer_courrierParQrcode(request) 

@routegec.route('/genererReferenceDepart',methods=['POST','GET'])
def genererReferenceDepart():
    return GecService.generer_reference(request.form) 


