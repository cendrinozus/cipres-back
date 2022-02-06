from datetime import datetime
from app.main import  db
from app.main.models.ged.conteneur import Conteneur
from flask_mail import Message
from flask import current_app, jsonify, make_response, redirect,request, send_from_directory
from sqlalchemy import text
import os
import pdfplumber
from werkzeug.utils import secure_filename
from app.main.models.GenericSchema import GenericSchema
from app.main.models.ged.compartiment import Compartiment
from app.main.models.ged.document import Document
from app.main.models.ged.type_document import TypeDocument
from app.main.models.ged.etagere import Etagere
from app.main.models.ged.meuble import Meuble   
from app.main.models.ged.salle import Salle   
from app.main.models.generic.parametre import Parametre
from app.main.models.generic.utilisateur import Utilisateur



def getInfosConteneur(params):
    conteneur_id =params.get('id')
    codeCompartiment="NEANT"
    codeEtagere="NEANT"
    codeMeuble="NEANT"
    codeSalleNom="NEANT"
    positionDansCompartiment="0"

    leConteneur=db.session.query(Conteneur).filter_by(id=conteneur_id).first()
    reponse={}
    reponse["conteneurId"]=leConteneur.id
    reponse["typeConteneur"]=leConteneur.type
    reponse["conteneur"]='<center><b><font color="#256FBC"; font size="10px";> '\
    +leConteneur.type+ ' ' + leConteneur.code

    if(leConteneur.positionDansCompartiment):
        positionDansCompartiment=str(leConteneur.positionDansCompartiment)
    leCompartiment=leConteneur.compartiment
    if(leCompartiment):
        codeCompartiment=leCompartiment.code
        lEtagere=leCompartiment.etagere
        if (lEtagere):
            codeEtagere=lEtagere.code
            leMeuble=lEtagere.meuble
            if(leMeuble):
                codeMeuble=leMeuble.code
                laSalle=leMeuble.salle
                if(laSalle):
                    codeSalleNom=laSalle.code+'-'+laSalle.nom


    reponse["compartiment"]='<pre><b><font color="#256FBC";> COMPARTIMENT : </font><font color="red";>'\
        +codeCompartiment+'</font></b></pre>'
    reponse["position"]='<pre><b><font color="#256FBC";> POSITION : </font><font color="red";>'\
        +positionDansCompartiment+'</font></b></pre>'
    reponse["etagere"]='<pre><b><font color="#256FBC";> PALETTE : </font><font color="red";>'+\
        codeEtagere+'</font></b></pre>'
    reponse["meuble"]= '<pre><b><font color="#256FBC";> MEUBLE : </font><font color="red";>'+codeMeuble+'</font></b></pre>'
    reponse["salle"]= '<pre><b><font color="#256FBC";> SALLE : </font><font color="red";>'+codeSalleNom+'</font></b></pre>'

    return jsonify(reponse)


def getCompartimentsMeuble(params):
    id_meuble=params.get("id")
    compartiments=db.session.query(Compartiment).from_statement(text("SELECT c.* FROM \
        ged_compartiment c JOIN ged_etagere e ON c.etagere_id=e.id \
        JOIN ged_meuble m ON e.meuble_id=m.id WHERE m.id=:idmeuble")).params(idmeuble=id_meuble).all()
    CompartimentSchema=GenericSchema(Compartiment).add_schema().Schema(many=True)
    return jsonify({"success":True,"data":CompartimentSchema.dump(compartiments)})



def get_compartiments_non_pleins():
    compartiments = db.session.query(Compartiment).filter(Compartiment.prochainePositionLibre <= Compartiment.capacite).all()
    compartiment_schema=GenericSchema(Compartiment).add_schema().Schema(many=True)
    response_object = {
        'success': True,
        'data':compartiment_schema.dump(compartiments),
        'total':len(compartiments)
    }
    return response_object,200



def save_document(params):
    laDate=datetime.now()
    UPLOAD_FOLDER = Parametre(code="P3").get_valeur()+laDate.strftime('%Y%m%d')
    #recupération des information du front
    utilisateur_id=params.args.get("utilisateurId")
    if 'fichiers[]' not in params.files: # on verifie si l'url contient des fichier et on les recupere
        return {"success":False}
    fichiers  = params.files.getlist('fichiers[]')
    conteneur_id=params.form.get("conteneur_id")
    typeDocument_id=params.form.get("typeDocument_id")
    dateDuDocument=params.form.get("dateDuDocument")
    typeDocument=db.session.query(TypeDocument).filter_by(id=typeDocument_id).first()
     
    nomsUtilisateur=db.session.query(Utilisateur).filter_by(id=utilisateur_id).first().getNoms() #recuperation des informations de l'utilisateur
    
    if not os.path.isdir(UPLOAD_FOLDER):#création du repertoire de chargement des fichiers s'il n'existe pas
        os.mkdir(UPLOAD_FOLDER,0o666)
    i=0 
   
    for file in fichiers: # pour chaque fichier on crée un document, on udpload le fichier puis on enrégistre le document
        if file:
            try:
                i+=1
                currentdate=datetime.now()
                nomFichier = secure_filename(file.filename)
                document=Document(nom=get_fichier_nom_ou_extension(nomFichier,0), numerise=True, typeDocument_id=typeDocument_id,\
                conteneur_id=conteneur_id, utilisateur_id=utilisateur_id,dateDuDocument=dateDuDocument,dureeDeVie=typeDocument.dureeDeVie,\
                reference=typeDocument.code+'-'+str(i))
                document.repertoire=laDate.strftime('%Y%m%d')
                document.url=currentdate.strftime('%Y%m%d/%H%M%S')+'U'+utilisateur_id+'-'+str(i)+get_fichier_nom_ou_extension(nomFichier,1)
                document.dateEnregistrement=currentdate.strftime('%d/%m/%Y %H:%M:%S')
                document.trace='<b>Le '+currentdate.strftime('%d/%m/%Y à %H:%M:%S')+\
                '<font color="red"> Document</font></b> enregistré par <font color="#256FBC">'+\
                nomsUtilisateur+'</font>.<br/><br/>'
                document.motsCles=document.nom
                destination_fichier=os.path.join(UPLOAD_FOLDER, document.url.split('/')[1])
                
                file.save(destination_fichier) #copie du fichier vers la destination

                db.session.add(document)
                db.session.commit()
                db.session.flush()
                try:
                    if(params.form.get("alerterUtilisateursDocument")):
                        SendMail(document.id,document.nom,nomsUtilisateur,False) #false si SendMail n'est pas appelé du controleur
                except Exception as e :
                    print(e)
                    return {"mail":False}

            except Exception as e:
                return {"success":False}

    return {"success":True}


def UpdateDocument(params):
    document_id=params.args.get('utilisateurId')
    item =db.session.query(Document).filter_by(id=params.form.get('id')).first()
    for p in params.form:
        valeur=params.form.get(p)
        if(params.form.get(p)=='true'):
            valeur=1
        setattr(item,p,valeur)
    db.session.merge(item)
    db.session.commit()
    return {'success': True}

def Download(params):
    url=Parametre(code="P3").get_valeur()+ params.get("nom")
    print("*******************")
    print(url)
    nom_fichier=params.get("nom").split('/')
    response = make_response(url)
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = \
            'inline; filename=%s.pdf' % nom_fichier
    
    '''if(get_fichier_nom_ou_extension(url,1)==".pdf"):
        return os.startfile(url)'''
    return  response
    return send_from_directory(Parametre(code="P3").GetValeur()+'/'+nom_fichier[0],\
         nom_fichier[1], as_attachment=False) 

def SendMail(document_id,document_nom,nom_utilisateur,fromController):
    mail=Parametre().SetMailInfos()#parametre smpt mail depuis la class Parametre
    msg = Message("Information d'archivage")
    utilisateurs=db.session.query(Utilisateur).from_statement(text("SELECT U.* FROM ged_document D \
    JOIN ged_type_document T ON D.typeDocument_id=T.id JOIN generic_droit GD ON T.codeDroit=GD.code \
    JOIN generic_profil_droits PD ON GD.id=PD.Droit_id JOIN generic_profil P ON PD.Profil_id=P.id \
    JOIN generic_groupe GG ON GG.profil_id=P.id JOIN generic_groupe_utilisateurs GU ON GU.Groupe_id=GG.id \
    JOIN generic_utilisateur U ON U.id=GU.Utilisateur_id WHERE D.id=:doc_id")).params(doc_id=document_id).all()
    if utilisateurs:
        for user in utilisateurs:
            if(user.email):
                msg.add_recipient(user.email)

    if(fromController):
        le_document=db.session.query(Document).filter_by(id=document_id).first()
        document_nom=le_document.nom
        nom_utilisateur=le_document.utilisateur.getNoms()
    #msg.html = f"<b>Le document '{document_nom}' est chargé par '{nom_utilisateur}' et est prêt pour consultation</b>"
    msg.html = f"<b>Le document '{document_nom}' est chargé par '{nom_utilisateur}' et est prêt pour consultation</b>"
    mail.send(msg)
    return {"success":True}

def get_fichier_nom_ou_extension(filename,type):#type=0 ou 1, si 0 nom sinon extension
    return os.path.splitext(filename)[type]

def extraire_mots_cles(params):
    dossier = Parametre(code="P3").get_valeur()
    id_document=params.get('id')
    document=db.session.query(Document).filter_by(id=id_document).first()
    fichier=dossier+document.url
    id_page_a_extraire=int(params.get('numPageOcr'))
    text="ss"
    os.system(f'ocrmypdf {fichier} sortie.pdf')
    with pdfplumber.open('sortie.pdf') as pdf:
        #première page
        page = pdf.pages[id_page_a_extraire-1]
        print("*****************************************")
        print(text)
        print("*****************************************")
    response_object = {
        'success': True,
        'contenu':text
    }
    return response_object,200

def reorganiser_compartiment(params):
    id_compartiment=params.get('id')
    compartiment=db.session.query(Compartiment).filter_by(id=id_compartiment).first()
    compartiment.reorganiser()
    compartiment_schema=GenericSchema(Compartiment).add_schema().Schema(many=False)
    response_object = {
        'success': True,
        'data':compartiment_schema.dump(compartiment),
        'total':len(compartiment)
    }
    return response_object,200




