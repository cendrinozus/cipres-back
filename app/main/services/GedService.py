#GedService regroupe tous les services génériques du package Ged qui sont utilisés dans l'application. Ces services retounent des json qui sont exploités par le front
#Les services GED font référence à tout traitement en dehors des CRUD de GenericService.py, qui sont fait sur les meubles, etagères, compartiments, conteneurs,documents
# les CRUD concernant les documents sont directements traités ici
from datetime import datetime
from xmlrpc.client import DateTime
from app.main import  db
from app.main.models.ged.conteneur import Conteneur
from flask import jsonify, make_response, redirect,request, send_from_directory,send_file
from sqlalchemy import text, true
import os
import shutil
import pdfplumber
from PyPDF2 import PdfFileReader,PdfFileWriter,PdfFileMerger 
from PIL import Image, ImageFont, ImageDraw
from io import BytesIO
import qrcode
from reportlab.pdfgen import canvas
from docx import Document as Doc
from docx.shared import Pt,Inches
from werkzeug.utils import secure_filename
from app.main.models.GenericSchema import GenericSchema
from app.main.models.ged.compartiment import Compartiment
from app.main.models.ged.document import Document
from app.main.models.ged.type_document import TypeDocument
from app.main.models.ged.sous_type_document import SousTypeDocument
from app.main.models.ged.etagere import Etagere
from app.main.models.ged.meuble import Meuble   
from app.main.models.ged.salle import Salle   
from app.main.models.generic.parametre import Parametre
from app.main.models.generic.trace import Trace
from app.main.models.generic.utilisateur import Utilisateur
from app.main.models.generic.etat import Etat
from app.main.models.ged.demande import Demande
from app.main.models.gec.armoire import Armoire
from app.main.models.gec.casier import Casier
from app.main.models.gec.cconteneur import Cconteneur
from app.main.models.gec.courrier_arrivee import CourrierArrivee
from app.main.models.gec.courrier_depart import CourrierDepart
from app.main.models.gec.lot_courrier import LotCourrier   
from app.main.models.gec.palette import Palette 
from app.main.models.gec.poste_enregistrement import PosteEnregistrement
from app.main.models.gec.sous_type_courrier_arrivee import SousTypeCourrierArrivee
from app.main.models.gec.sous_type_courrier_depart import SousTypeCourrierDepart
from app.main.models.gec.type_courrier_arrivee import TypeCourrierArrivee
from app.main.models.gec.type_courrier_depart import TypeCourrierDepart   




def  lister_documents_sousType(params):
    if(params.get("start")):
        requette= "select * from ged_document where sousTypeDocument_id in (select  id from ged_sous_type_document where sousTypeDocument_id =:sousTypeDocumentId " \
        ") LIMIT :limit OFFSET "+params.get("start")
    else:
        requette= "select * from ged_document where sousTypeDocument_id in (select  id from ged_sous_type_document where sousTypeDocument_id =:sousTypeDocumentId " \
        ") LIMIT :limit OFFSET 0"
    requeteTotal = "select count(*) as total from ged_document where sousTypeDocument_id in (select  id from ged_sous_type_document where sousTypeDocument_id =:sousTypeDocumentId )"
    try:
        results=[dict(ligne) for ligne in db.session.execute(text(requette),{"sousTypeDocumentId":params.get("sousTypeDocumentId"),"limit":params.get("limit")})]
    except Exception as e:
        return {"success":False}

    
    return jsonify({"data":results,"total":db.session.execute(text(requeteTotal),{"sousTypeDocumentId":params.get("sousTypeDocumentId")}).first()[0]})

def getInfosConteneur(params):
    conteneur_id =params.get('id') #recuparation de l'id du conteneur de l'url
    #initialisation des informations
    codeCompartiment="NEANT"
    codeEtagere="NEANT"
    codeMeuble="NEANT"
    codeSalleNom="NEANT"
    positionDansCompartiment="0"
    # recuparation du conteneur de la base ensuite de ses informations qu'on met dans un dictionnaire
    leConteneur=db.session.query(Conteneur).filter_by(id=conteneur_id).first()
    reponse={}
    reponse["conteneurId"]=leConteneur.id
    reponse["typeConteneur"]=leConteneur.type
    reponse["conteneur"]='<center><b><font color="#256FBC"; face="Courier New" size="15"> <u>'\
    +leConteneur.type+ ' ' + leConteneur.code+'</u></font></b></center>'

    if(leConteneur.positionDansCompartiment):
        positionDansCompartiment=str(leConteneur.positionDansCompartiment)
    leCompartiment=leConteneur.compartiment
    if(leCompartiment): #ici , si le compartiment de conteneur existe, on recupere l'etagere ensuite le meuble et la salle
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

    # on dépose les information récupéré ci-dessus dans le dictionnaire qu'on retourne au front sous forme de json
    reponse["compartiment"]='<pre><b><font color="#256FBC";> COMPARTIMENT : </font><font color="red";>'\
        +codeCompartiment+'</font></b></pre>'
    reponse["position"]='<pre><b><font color="#256FBC";> POSITION     : </font><font color="red";>'\
        +positionDansCompartiment+'</font></b></pre>'
    reponse["etagere"]='<pre><b><font color="#256FBC";> PALETTE      : </font><font color="red";>'+\
        codeEtagere+'</font></b></pre>'
    reponse["meuble"]= '<pre><b><font color="#256FBC";> MEUBLE       : </font><font color="red";>'+codeMeuble+'</font></b></pre>'
    reponse["salle"]= '<pre><b><font color="#256FBC";> SALLE        : </font><font color="red";>'+codeSalleNom+'</font></b></pre>'
    reponse["formtatQRCode"]=leConteneur.type+ ' ' + leConteneur.code+"\n\r COMPARTIMENT: "+codeCompartiment+\
        "\n\r POSITION: "+positionDansCompartiment+"\n\r PALETTE:"+codeEtagere+"\n\r MEUBLE: "+codeMeuble+"\n\r SALLE: "+codeSalleNom

    return jsonify(reponse)


def getInfosCconteneur(params):
    Cconteneur_id =params.get('id') #recuparation de l'id du Cconteneur de l'url
    #initialisation des informations
    codeCasier="NEANT"
    codePalette="NEANT"
    codeArmoire="NEANT"
    codeBureau="NEANT"
    positionDansCasier="0"
    # recuparation du Cconteneur de la base ensuite de ses informations qu'on met dans un dictionnaire
    leCconteneur=db.session.query(Cconteneur).filter_by(id=Cconteneur_id).first()
    reponse={}
    reponse["conteneurId"]=leCconteneur.id
    reponse["typeCconteneur"]=leCconteneur.type
    reponse["conteneur"]='<center><b><font color="#256FBC"; font size="10px";> '\
    +leCconteneur.type+ ' ' + leCconteneur.code + '</font></b><br/><br/>[ '+leCconteneur.description+' ]</center>'

    if(leCconteneur.positionDansCasier):
        positionDansCasier=str(leCconteneur.positionDansCasier)
    leCasier=leCconteneur.casier
    if(leCasier): #ici , si le casier de conteneur existe, on recupere la palette ensuite l'armoire et le poste d'enrégistrement
        codeCasier=leCasier.code
        laPalette=leCasier.palette
        if (laPalette):
            codePalette=laPalette.code
            lArmoire=laPalette.armoire
            if(lArmoire):
                codeArmoire=lArmoire.code
                lePosteEnregistrement=lArmoire.posteenregistrement
                if(lePosteEnregistrement):
                    codeBureau=lePosteEnregistrement.code+'-'+lePosteEnregistrement.libelle
    # on dépose les information récupéré ci-dessus dans le dictionnaire qu'on retourne au front sous forme de json
    reponse["casier"]='<pre><b><font color="#256FBC";> CASIER      : </font><font color="red";>'\
        +codeCasier+'</font></b></pre>'
    reponse["position"]='<pre><b><font color="#256FBC";> POSITION    : </font><font color="red";>'\
        +positionDansCasier+'</font></b></pre>'
    reponse["palette"]='<pre><b><font color="#256FBC";> PALETTE     : </font><font color="red";>'+\
        codePalette+'</font></b></pre>'
    reponse["armoire"]= '<pre><b><font color="#256FBC";> ARMOIRE     : </font><font color="red";>'+codeArmoire+'</font></b></pre>'
    reponse["bureau"]= '<pre><b><font color="#256FBC";> BUREAU      : </font><font color="red";>'+codeBureau+'</font></b></pre>'
    reponse["formtatQRCode"]= "BUREAU: "+codeBureau+"\n\rARMOIRE: "+codeArmoire+"\n\rPALETTE:"+codePalette+\
        "\n\rCASIER: "+codeCasier+"\n\r"+leCconteneur.type+ ' ' + leCconteneur.code+"\n\rPOSITION: "+positionDansCasier


    return jsonify(reponse)


def getCompartimentsMeuble(params): # retoune le compartiment dont l'id du meuble est passé en parametre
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
    dateDuDocument=params.form.get("dateDuDocument")
    motsCles=params.form.get("motsCles")
    titre=params.form.get("titre")
    physique=params.form.get("physique")

    conteneur=db.session.query(Conteneur).filter_by(id=conteneur_id).first()
    if(conteneur) :   
        typeDocument= conteneur.typedocument
        sousTypeDocument =conteneur.soustypedocument 
        nomSousTypeDocument=''       
        l_utilisateur=db.session.query(Utilisateur).filter_by(id=utilisateur_id).first() #recuperation des informations de l'utilisateur
        try:
            if not os.path.isdir(UPLOAD_FOLDER):#création du repertoire de chargement des fichiers s'il n'existe pas
                os.mkdir(UPLOAD_FOLDER,0o777)
        except:
            save_trace(params.form,f"Erreur création dossier Document <b>{str(e)}</b>", "CREATION DOSSIER")
            return {"success":False}
        i=0 
        les_Docs_to_send_by_mail=""
        for file in fichiers: # pour chaque fichier on crée un document, on udpload le fichier puis on enrégistre le document
            if file:
                try:
                    i+=1
                    currentdate=datetime.now()
                    nomFichier = secure_filename(file.filename)
                    #création d'un objet document et instanciation
                    document=Document(nom=get_fichier_nom_ou_extension(nomFichier,0), numerise=True, typeDocument_id=typeDocument.id,\
                    conteneur_id=conteneur_id, dateDuDocument=dateDuDocument,dureeDeVie=typeDocument.dureeDeVie,\
                    titre=titre,physique=physique)
                    document.repertoire=laDate.strftime('%Y%m%d')
                    document.url=currentdate.strftime('%Y%m%d/%H%M%S')+'U'+utilisateur_id+'-'+str(i)+get_fichier_nom_ou_extension(nomFichier,1)
                    document.dateEnregistrement=currentdate.strftime('%d/%m/%Y %H:%M:%S')
                    document.archive=1
                    if(not conteneur.compartiment_id):
                        document.archive=0
                        if('VIR' in conteneur.code):
                            document.sousTypeDocument_id=None
                            document.physique=0
                        else:
                            document.sousTypeDocument_id=sousTypeDocument.id
                            nomSousTypeDocument=sousTypeDocument.nom
                    else:
                        document.sousTypeDocument_id=sousTypeDocument.id
                        nomSousTypeDocument=sousTypeDocument.nom
                    document.demandeurs="-"
                    document.trace='<b>Le '+currentdate.strftime('%d/%m/%Y à %H:%M:%S')+\
                    '<font color="red"> Document</font></b> enregistré par <font color="#256FBC">'+\
                    l_utilisateur.getNoms()+'</font>.<br/><br/>'

                    les_Docs_to_send_by_mail += "<b>- Titre:</b> "+document.titre+", <b>Nom:</b> "+document.nom+"<br/>"                    
                    #Formation du mot clé à partir du NomSousTypeDocument+NomTypeDocument+NomDocument+MotsClés+TitreDocuement
                    document.motsCles=nomSousTypeDocument +" "+typeDocument.nom+" "+document.nom+" "+motsCles+" "+document.titre
                    destination_fichier=os.path.join(UPLOAD_FOLDER, document.url.split('/')[1])
                    file.save(destination_fichier) #copie du fichier vers la destination
                    
                    db.session.add(document)
                    try:
                        db.session.commit()
                        db.session.flush()
                    except:
                        return {"success":False}
                    #save_trace(params.form,f"Ajout <b>{document}</b>", "AJOUT DOCUMENT")
                    
                except Exception as e:
                    save_trace(params.form,f"Erreur enregistrement document <b>{str(e)}</b>", "ENREGISTREMENT DOCUMENT")
                    return {"success":False}
        try:# on alerte les utilisateurs qui on droit sur le document
            if(params.form.get("alerterUtilisateursDocument")=='true'):
                l_utilisateur.Send_Mail_Document(document.sousTypeDocument_id,les_Docs_to_send_by_mail)
        except Exception as e :
            save_trace(params.form,f"Erreur envoi de mail <b>{str(e)}</b>", "ENVOI MAIL DOCUMENT")
    return {"success":True,"total":i}


def reprise_document_existant(params): # les fichiers de repertoir de l'existant on des noms sous le formats suivant codeDuConteur++Mots clés++NomDuFichier
    laDate=datetime.now()
    UPLOAD_FOLDER = Parametre(code="P3").get_valeur()+laDate.strftime('%Y%m%d')
    SOURCE_FOLDER=Parametre(code="P8").get_valeur()
    #recupération des information du front
    utilisateur_id="1"
    #on teste si le repertoir des documents existe
    fichiers  = os.listdir(SOURCE_FOLDER)
    if(len(fichiers)==0):
        return {"success":False}
    try:
        if not os.path.isdir(UPLOAD_FOLDER):#création du repertoire de chargement des fichiers s'il n'existe pas
            os.mkdir(UPLOAD_FOLDER,0o777)
    except Exception as e:
        save_trace(params,f"Erreur création dossier Document <b>{str(e)}</b>", "CREATION DOSSIER")
        return {"success":False}
    i=0 
    cpt=0
   
    for file in fichiers: # pour chaque fichier on crée un document, on udpload le fichier puis on enrégistre le document
        if file:
            try:
                i+=1
                currentdate=datetime.now()
                code_motsCle_nom_fichier=file.split("++")# récupération du codeConteneur, mots clés et nomFichier dans une liste
                nomFichier=""
                codeConteneur=""
                motsCle =""
                # si la taille de la liste est 3 on a les trois éléments à savoir codeConteneur, motsClé et NomFichier, autrement on a CodeConteneur et NomFichier
                if(len(code_motsCle_nom_fichier)==3):
                    nomFichier = code_motsCle_nom_fichier[2]
                    codeConteneur= code_motsCle_nom_fichier[0]
                    motsCle= code_motsCle_nom_fichier[1]
                elif (len(code_motsCle_nom_fichier)==2):
                    nomFichier = code_motsCle_nom_fichier[1]
                    codeConteneur= code_motsCle_nom_fichier[0]
                # on vérifie si le conteneur existe               
                conteneur=db.session.query(Conteneur).filter_by(code=codeConteneur).first()
                if(conteneur) :   
                    typeDocument= conteneur.typedocument
                    sousTypeDocument =conteneur.soustypedocument
                    dateDuDocument=currentdate.strftime('%d/%m/%Y')
                    nomSousTypeDocument=''
                    l_utilisateur=db.session.query(Utilisateur).filter_by(id=utilisateur_id).first() #recuperation des informations de l'utilisateur
                    #création d'un objet document et instanciation
                    document=Document(nom=get_fichier_nom_ou_extension(nomFichier,0), numerise=True, typeDocument_id=typeDocument.id,\
                    conteneur_id=conteneur.id, dateDuDocument=dateDuDocument,dureeDeVie=typeDocument.dureeDeVie,\
                    titre=motsCle)
                    document.repertoire=laDate.strftime('%Y%m%d')
                    document.url=currentdate.strftime('%Y%m%d/%H%M%S')+'U'+utilisateur_id+'-'+str(i)+get_fichier_nom_ou_extension(nomFichier,1)
                    document.dateEnregistrement=currentdate.strftime('%d/%m/%Y %H:%M:%S')
                    document.demandeurs="-"
                    document.archive=1
                    if(not conteneur.compartiment_id):
                        document.archive=0
                        if('VIR' in conteneur.code):
                            document.sousTypeDocument_id=None
                        else:
                            document.sousTypeDocument_id=sousTypeDocument.id
                            nomSousTypeDocument=sousTypeDocument.nom
                    else:
                        document.sousTypeDocument_id=sousTypeDocument.id
                        nomSousTypeDocument=sousTypeDocument.nom
                    document.trace='<b>Le '+currentdate.strftime('%d/%m/%Y à %H:%M:%S')+\
                    '<font color="red"> Document</font></b> enregistré par <font color="#256FBC">'+\
                    l_utilisateur.getNoms()+'</font>.<br/><br/>'
                    
                    #Formation du mot clé à partir du NomSousTypeDocument+NomTypeDocument+NomDocument+MotsClés+TitreDocuemente
                    document.motsCles=nomSousTypeDocument+ " "+typeDocument.nom+" "+document.nom+" "+motsCle
                    destination_fichier=os.path.join(UPLOAD_FOLDER, document.url.split('/')[1])
                    
                    #copie du fichier vers la destination
                    shutil.copyfile(SOURCE_FOLDER+file, destination_fichier)
                    os.remove(SOURCE_FOLDER+file)
                    db.session.add(document)
                    db.session.commit()
                    db.session.flush()
                    cpt+=1
                    
                else:
                    save_trace(params,f"Le Conteneur <b>{codeConteneur} n'existe pas</b>", "ENREGISTREMENT DOCUMENT")

            except Exception as e:
                save_trace(params,f"Erreur enregistrement document <b>{str(e)}</b>", "ENREGISTREMENT DOCUMENT")
                return {"success":False}

    return {"success":True,"total fichier":str(len(fichiers)),"total import":str(cpt)}


def reprise_document_par_lot(params): # les fichiers de repertoir de l'existant on des noms sous le formats suivant codeDuConteur++Mots clés++NomDuFichier
    laDate=datetime.now()
    SOURCE_FOLDER=Parametre(code="P8").get_valeur()
    UPLOAD_FOLDER = Parametre(code="P3").get_valeur()+laDate.strftime('%Y%m%d')
    #recupération des information du front
    utilisateur_id=params.args.get("utilisateurId")
    physique=params.form.get("physique")
    #recuperation des fichiers et copie vers le repertoire existant
    if 'fichiers[]' not in params.files: # on verifie si l'url contient des fichier et on les recupere
        return {"success":False,"totalFichiers":0,"totalImportes":0} 
    les_fichiers  = params.files.getlist('fichiers[]')
    for file in les_fichiers: # pour chaque fichier on crée un document, on udpload le fichier puis on enrégistre le document
        if(file):
            try:
                destination_fichier=os.path.join(SOURCE_FOLDER,file.filename)
                file.save(destination_fichier) #copie du fichier vers la destination
            except Exception as ex:
                save_trace(params.form,f"Erreur de copie du Document <b>{file.filename}</b>", "COPIE DOCUMENT")
               
    #on teste si le repertoir des documents existe
    fichiers  = os.listdir(SOURCE_FOLDER)
    if(len(fichiers)==0):
        return {"success":False,"totalFichiers":0,"totalImportes":0} 
    try:
        if not os.path.isdir(UPLOAD_FOLDER):#création du repertoire de chargement des fichiers s'il n'existe pas
            os.mkdir(UPLOAD_FOLDER,0o777)
    except Exception as e:
        save_trace(params.form,f"Erreur création dossier Document <b>{str(e)}</b>", "CREATION DOSSIER")
        return {"success":False,"totalFichiers":0,"totalImportes":0}  
    i=0 
    cpt=0
    
    for file in fichiers: # pour chaque fichier on crée un document, on udpload le fichier puis on enrégistre le document
        if file:
            try:
                i+=1
                currentdate=datetime.now()
                code_motsCle_nom_fichier=file.split("++")# récupération du codeConteneur, mots clés et nomFichier dans une liste
                nomFichier=""
                codeConteneur=""
                motsCle =""
                # si la taille de la liste est 3 on a les trois éléments à savoir codeConteneur, motsClé et NomFichier, autrement on a CodeConteneur et NomFichier
                if(len(code_motsCle_nom_fichier)==3):
                    nomFichier = code_motsCle_nom_fichier[2]
                    codeConteneur= code_motsCle_nom_fichier[0]
                    motsCle= code_motsCle_nom_fichier[1]
                elif (len(code_motsCle_nom_fichier)==2):
                    nomFichier = code_motsCle_nom_fichier[1]
                    codeConteneur= code_motsCle_nom_fichier[0]
                # on vérifie si le conteneur existe               
                conteneur=db.session.query(Conteneur).filter_by(code=codeConteneur).first()
                if(conteneur) :  
                    typeDocument= conteneur.typedocument
                    sousTypeDocument =conteneur.soustypedocument
                    dateDuDocument=currentdate.strftime('%d/%m/%Y')
                    nomSousTypeDocument=''
                    l_utilisateur=db.session.query(Utilisateur).filter_by(id=utilisateur_id).first() #recuperation des informations de l'utilisateur
                    #création d'un objet document et instanciation
                    document=Document(nom=get_fichier_nom_ou_extension(nomFichier,0), numerise=True, typeDocument_id=typeDocument.id,\
                    conteneur_id=conteneur.id, dateDuDocument=dateDuDocument,dureeDeVie=typeDocument.dureeDeVie,\
                    titre=motsCle,physique=physique)
                    document.repertoire=laDate.strftime('%Y%m%d')
                    document.url=currentdate.strftime('%Y%m%d/%H%M%S')+'U'+utilisateur_id+'-'+str(i)+get_fichier_nom_ou_extension(nomFichier,1)
                    document.dateEnregistrement=currentdate.strftime('%d/%m/%Y %H:%M:%S')
                    document.demandeurs="-"
                    document.archive=1
                    if(not conteneur.compartiment_id):
                        document.archive=0
                        if('VIR' in conteneur.code):
                            document.sousTypeDocument_id=None
                            document.physique=0
                        else:
                            document.sousTypeDocument_id=sousTypeDocument.id
                            nomSousTypeDocument=sousTypeDocument.nom
                    else:
                        document.sousTypeDocument_id=sousTypeDocument.id
                        nomSousTypeDocument=sousTypeDocument.nom
                    document.trace='<b>Le '+currentdate.strftime('%d/%m/%Y à %H:%M:%S')+\
                    '<font color="red"> Document</font></b> enregistré par <font color="#256FBC">'+\
                    l_utilisateur.getNoms()+'</font>.<br/><br/>'
                    
                    #Formation du mot clé à partir du NomSousTypeDocument+NomTypeDocument+NomDocument+MotsClés+TitreDocuemente
                    document.motsCles=nomSousTypeDocument+ " "+typeDocument.nom+" "+document.nom+" "+motsCle
                    destination_fichier=os.path.join(UPLOAD_FOLDER, document.url.split('/')[1])
                    
                     
                    #copie du fichier vers la destination
                    shutil.copyfile(SOURCE_FOLDER+file, destination_fichier)
                    os.remove(SOURCE_FOLDER+file)
                    db.session.add(document)
                    db.session.commit()
                    db.session.flush()
                    cpt+=1
                else:
                    save_trace(params.form,f"Le Conteneur <b>{codeConteneur} n'existe pas</b>", "ENREGISTREMENT DOCUMENT")

            except Exception as e:
                save_trace(params.form,f"Erreur enregistrement document <b>{str(e)}</b>", "ENREGISTREMENT DOCUMENT")
                return {"success":False,"totalFichiers":0,"totalImportes":0} 

    return {"success":True,"totalFichiers":str(len(fichiers)),"totalImportes":str(cpt)}
  

def UpdateDocument(params):
    current_user=""
    document_id=params.form.get('id') # le document qu'on veut modifier
    document =db.session.query(Document).filter_by(id=document_id).first()
    if(params.form.get("lastUserId")):
        current_user=db.session.query(Utilisateur).filter_by(id=params.form.get("lastUserId")).first().getNoms()
    majdocument="<b>MODIFICATIONS EFFECTUEES:</b> <br/>"
    for p in params.form:
        valeur=params.form.get(p)
       
        if(p not in ['extraireMotsCles','numPageOcr','classe','lastUserId','trace','sousTypeDocument_id']):
            if(not (str(valeur) == str(getattr(document,p)))):
                majdocument+= '<b>'+p+'</b> : '+str(getattr(document,p))+' -> '+str(valeur)+'<br/>'
        if(params.form.get(p)=='true'):
            valeur=1
        elif(params.form.get(p)=='false'):
            valeur=0
        elif(params.form.get(p)==''):
            valeur=None  
        setattr(document,p,valeur)
    document.trace+='<br/>- <b>Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+\
        ', <font color="red"> Document</font></b> modifié par <font color="#256FBC">'+current_user+'</font>.<br/>'+majdocument
    
    db.session.merge(document)
    try:
        db.session.commit()
        save_trace(params.form,f"Modification <b>{document}</b>", "MODIFICATION DOCUMENT")
    except Exception as e:
        save_trace(params.form,f"Erreur modification document <b>{str(e)}</b>", "MODIFICATION DOCUMENT")
        return {'success': False}

    return {'success': True}

def UpdateConteneurDocument(params):
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.form.get("lastUserId")).first() #recuperation des informations de l'utilisateur
    documents_to_be_updated=[] # dans cette liste, on dépose les documents qu'on veut modifier
    if('ids' in params.form):
        documents_to_be_updated=params.form.get('ids').split(',')
    elif('id' in  params.form):
        documents_to_be_updated.append(params.form.get('id'))
    #si on veut changer de conteneur
    conteneur=db.session.query(Conteneur).filter_by(id=params.form.get('conteneur_id')).first()
    les_Docs_to_send_by_mail=""
    for id_doc in documents_to_be_updated: #pour chaque document de la liste on récupere les informations
        item =db.session.query(Document).filter_by(id=id_doc).first()
        if(item.conteneur_id != conteneur.id) :  # si le conteneur est diférent de l'ancien alors on envoie un mail avec les informations suivante à récuperer 
            item.archive=1
            if(conteneur.compartiment_id==None):
                item.archive=0
            if('VIR' in conteneur.code): 
                item.sousTypeDocument_id=None
            else:
                item.sousTypeDocument_id=conteneur.soustypedocument.id
            
            item.typeDocument_id= conteneur.typedocument.id
            titre=item.titre
            if titre==None or titre.strip()=="":
                titre="..."
            les_Docs_to_send_by_mail += f"<b>- Titre:</b> {titre}, <b>Nom:</b> {item.nom}, <b>Conteneur:</b> {item.conteneur.code}<br/>"
            #on enregistre la trace sur le document
            item.trace+= "- <b>"+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+"</b> : Transfert du document du conteneur "+item.conteneur.code+" vers le conteneur "+conteneur.code+" par "+l_utilisateur.getNoms()+"<br/>"
            item.conteneur_id=conteneur.id    
        db.session.merge(item)
        try:
            db.session.commit()
            save_trace(params.form,f"Modification <b>{item}</b>", "MODIFICATION DOCUMENT")
        except Exception as e:
            save_trace(params.form,f"Erreur modification document <b>{str(e)}</b>", "MODIFICATION DOCUMENT")
            return {'success': False}

    try: # envoi des informations documents dans les mails de ceux qui ont droit
        if(les_Docs_to_send_by_mail!=""):
            l_utilisateur.Send_Mail_Document_transferes(item.sousTypeDocument_id,les_Docs_to_send_by_mail,conteneur)
    except Exception as e :
        save_trace(params.form,f"Erreur envoi de mail <b>{str(e)}</b>", "ENVOI MAIL DOCUMENT")

    return {'success': True}

def SendMail(params):
    le_document=db.session.query(Document).filter_by(id=params.get("id")).first()
    l_utilisateur=le_document.utilisateur
    les_Docs_to_send_by_mail = "<b>- Titre:</b> "+le_document.titre+", <b>Nom:</b> "+le_document.nom+"<br/>"
    return l_utilisateur.Send_Mail_Document(le_document.sousTypeDocument_id,les_Docs_to_send_by_mail)

def RequestDocument(params): # demande de document aux archivistes
    le_document=db.session.query(Document).filter_by(id=params.get("documentId")).first()
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("utilisateurId")).first()
    return l_utilisateur.Send_Mail_Requete_Document(l_utilisateur,le_document)

def ReceiveDocument(params): # reception de document des archivistes
    le_document=db.session.query(Document).filter_by(id=params.get("documentId")).first()
    la_demande=db.session.query(Demande).filter_by(id=params.get("demandeId")).first()
    le_document.utilisateur_id=params.get("requerantId")
    le_document.demandeurs=le_document.demandeurs.replace(params.get("requerantId")+'-','')
    la_demande.dateReceptionDocument=datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    
    try:
        save_changes(le_document)
        save_changes(la_demande)
    except Exception as e:
        return {'success': False}
        
    return {'success': True}

def ReturnDocument(params): # retour du document aux archivistes
    le_document=db.session.query(Document).filter_by(id=params.get("documentId")).first()
    la_demande=db.session.query(Demande).filter_by(id=params.get("demandeId")).first()
    le_document.utilisateur_id=None
    la_demande.dateRetourDocument=datetime.now().strftime('%d/%m/%Y %H:%M:%S')
        
    try:
        save_changes(le_document)
        save_changes(la_demande)
    except Exception as e:
        return {'success': False}
        
    return {'success': True}

def Download_document(params):
    url=Parametre(code="P3").get_valeur()+params.get("nom")
    nom_fichier=params.get("nom").split('/')
    '''if(get_fichier_nom_ou_extension(url,1)==".pdf"):
        return send_from_directory(Parametre(code="P3").get_valeur()+'/'+nom_fichier[0],\
         nom_fichier[1], as_attachment=False)'''
    #return os.startfile(url)
    return send_from_directory(Parametre(code="P3").get_valeur()+'/'+nom_fichier[0],\
         nom_fichier[1], as_attachment=False)

def Download_PieceComptable(params):
    nom_fichier=params.get("nom").split('/')

    return send_from_directory(Parametre(code="P24").get_valeur()+'/'+nom_fichier[0],\
         nom_fichier[1], as_attachment=False)

def Download_Decision(params):
    """ print("zzzzzzzzzzzzzzzzzzz")
    print(params) """
    nom_fichier=params.get("nom").split('/')

    return send_from_directory(Parametre(code="P25").get_valeur()+'/'+nom_fichier[0],\
         nom_fichier[1], as_attachment=False)

def Download_Piece_jointe(params):
    nom_fichier=params.get("nom").split('/')

    return send_from_directory(Parametre(code="P18").get_valeur()+'/'+nom_fichier[0],\
         nom_fichier[1], as_attachment=False)

def Download_etat_financier(params):
    nom_fichier=params.get("nom").split('/')

    return send_from_directory(Parametre(code="P30").get_valeur()+'/'+nom_fichier[0],\
         nom_fichier[1], as_attachment=False)

def DownloadLeCourrier(params):
    """ print("eeeeeeeeeeeeeeeeeee")
    print(params) """
    UPLOADFOLDER=Parametre(code="P16").get_valeur()
    file_url=UPLOADFOLDER+params.get("nom")
    classe=params.get("classe")
    idcourrier=params.get("id")
    idUtilisateur=params.get("lastUserId")
    le_courrier=None
    try:
        if(classe=="gec.CourrierArrivee"): #récupértion du courrier en fonction de la classe (arrivee ou depart)
            le_courrier=db.session.query(CourrierArrivee).filter_by(id=idcourrier).first()
        else:
            le_courrier=db.session.query(CourrierDepart).filter_by(id=idcourrier).first()
        
        if (os.path.isfile(file_url)):#si le fichier existe on l'ouvre sinon on ouvre le générique
            utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("lastUserId")).first()
            if('-'+idUtilisateur+'-' not in le_courrier.ouvertPar):
                le_courrier.ouvertPar+=idUtilisateur+"-"
                
                separationCommentaire=le_courrier.trace.split("- ACTIONS SUR LE COURRIER -</div></center><br/><br/>")
                if(len(separationCommentaire)>1):
                    le_courrier.trace=separationCommentaire[0]+"- ACTIONS SUR LE COURRIER -</div></center><br/><br/>"+\
                   '<b>- Le '+ datetime.now().strftime('%d/%m/%Y à %H:%M:%S')+' -</b> Ouvert par <font color="#256FBC">'+ utilisateur.getNoms()+'</font>.<br/><br/>' +separationCommentaire[1]
                else:
                    le_courrier.trace+= '<b>- Le '+ datetime.now().strftime('%d/%m/%Y à %H:%M:%S')+' -</b> Ouvert par <font color="#256FBC">'+ utilisateur.getNoms()+'</font>.<br/><br/>'
            
            le_courrier.numerise=True
            save_changes(le_courrier)
            nom_fichier=params.get("nom").split('/')
            return send_from_directory(UPLOADFOLDER+'/'+nom_fichier[0],nom_fichier[1], as_attachment=False)

        else:
            le_courrier.numerise=False
            save_changes(le_courrier)
    except :
        return send_from_directory(UPLOADFOLDER,"NonEncoreNumerise.pdf", as_attachment=False)
    

    return send_from_directory(UPLOADFOLDER,"NonEncoreNumerise.pdf", as_attachment=False)


def DownloadCourrier(params):
    """ print("eeeeeeeeeeeeee")
    print(params)  """
    UPLOADFOLDER=Parametre(code="P16").get_valeur()
    file_url=UPLOADFOLDER+params.get("nom")
    classe=params.get("classe")
    idcourrier=params.get("id")
    idUtilisateur=params.get("lastUserId")
    le_courrier=None
    if(classe=="gec.CourrierArrivee"): #récupértion du courrier en fonction de la classe (arrivee ou depart)
        le_courrier=db.session.query(CourrierArrivee).filter_by(id=idcourrier).first()
    else:
        le_courrier=db.session.query(CourrierDepart).filter_by(id=idcourrier).first()
    
    if (os.path.isfile(file_url)):#si le fichier existe on l'ouvre sinon on ouvre le générique
        utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("lastUserId")).first()
        if('-'+idUtilisateur+'-' not in le_courrier.ouvertPar):
            le_courrier.ouvertPar+=idUtilisateur+"-"
            separationCommentaire=le_courrier.trace.split("- ACTIONS SUR LE COURRIER -</div></center><br/><br/>")
            if(len(separationCommentaire)>1):
                le_courrier.trace=separationCommentaire[0]+"- ACTIONS SUR LE COURRIER -</div></center><br/><br/>"+\
                '<b>- Le '+ datetime.now().strftime('%d/%m/%Y à %H:%M:%S')+' -</b> Ouvert par <font color="#256FBC">'+ utilisateur.getNoms()+'</font>.<br/><br/>' +separationCommentaire[1]
            else:
                le_courrier.trace+= '<b>- Le '+ datetime.now().strftime('%d/%m/%Y à %H:%M:%S')+' -</b> Ouvert par <font color="#256FBC">'+ utilisateur.getNoms()+'</font>.<br/><br/>'
        
        le_courrier.numerise=True
        save_changes(le_courrier)
        nom_fichier=params.get("nom").split('/')
        return send_from_directory(UPLOADFOLDER+nom_fichier[0],nom_fichier[1], as_attachment=False)

    else:
        le_courrier.numerise=False
        save_changes(le_courrier)
        

    return send_from_directory(UPLOADFOLDER,"NonEncoreNumerise.pdf", as_attachment=False)


def addCourrierNumerique(params):
    """ print("TTTTTTTTTTTTTTT")
    print(params.form) """
    UPLOAD_FOLDER= Parametre(code="P16").get_valeur()
    urlCourrier =UPLOAD_FOLDER+params.form.get("urlCourrier")
    fichiers  = params.files.getlist('fichiers[]')
    #reference=params.form.get('referenceCourrier')
    try:
        if not os.path.isdir(UPLOAD_FOLDER+params.form.get("repertoireCourrier")):#création du repertoire de chargement des fichiers s'il n'existe pas
            os.mkdir(UPLOAD_FOLDER+params.form.get("repertoireCourrier"),0o777)
    except Exception as e:
        save_trace(params.form,f"Erreur création dossier Document <b>{str(e)}</b>", "CREATION DOSSIER")
        return {"success":False}  

    fichiers[0].save(urlCourrier) #copie du fichier vers la destination

    """  c=canvas.Canvas(urlCourrier)
    c.setFont('Helvetica',12)
    c.setFillColor("red")
    c.drawString(200,200,reference)
    c.showPage()
    c.save() """

    return {'success': True}

    

def get_fichier_nom_ou_extension(filename,type):#type=0 ou 1, si 0 nom sinon extension
    return os.path.splitext(filename)[type]

def extraire_mots_cles(params):
    dossier = Parametre(code="P3").get_valeur()
    dossier_temporaire=Parametre(code="P5").get_valeur()
    id_document=params.get('id')
    document=db.session.query(Document).filter_by(id=id_document).first()
    chemin_fichier=dossier+document.url
    num_page_a_extraire=int(params.get('numPageOcr'))
    try:
        if not os.path.isdir(dossier_temporaire):#création du repertoire temporaire des fichiers s'il n'existe pas
            os.mkdir(dossier_temporaire,0o777)
    except Exception as e:
        save_trace(params,f"Erreur création dossier temporaire <b>{str(e)}</b>", "CREATION DOSSIER TEMPORAIRE")
        return {"success":False}
    text=" "
    #on recupere le fichier à lire
    pdf_to_read=PdfFileReader(chemin_fichier, strict=False)
    pdfwriter=PdfFileWriter()
    #on ajouter au pdfwriter la page exacte à extraire
    pdfwriter.addPage(pdf_to_read.getPage(num_page_a_extraire-1))
    #on enregistre puis on ouvre ce fichier temporaire 
    fichier_tempo=f'{dossier_temporaire}tempo.pdf'
    with open(fichier_tempo,"wb") as lePDF:
        pdfwriter.write(lePDF)
        lePDF.close()
        try: # on rend le fichier temporaire copiable
            os.system(f'ocrmypdf {fichier_tempo} {dossier_temporaire}sortie.pdf --force-ocr')
            fichier_tempo=f'{dossier_temporaire}sortie.pdf'
            
        except Exception as e:
            print (e)
        # une fois le fichier copiable on le copie dans la variable text qu'on retourne au front
        with pdfplumber.open(fichier_tempo) as pdf:
                page = pdf.pages[0]
                text=page.extract_text()    
        #save_trace(params,f"Erreur extraction <b>{str(e)}</b>", "EXTRACTION DOCUMENT")
    response_object = {
        'success': True,
        'contenu':text
    }
    return response_object

def add_piece_jointe(params):
    dossier = Parametre(code="P3").get_valeur()
    dossier_temporaire= Parametre(code="P5").get_valeur()
    id_document=params.form.get('id')
    document=db.session.query(Document).filter_by(id=id_document).first()
    chemin_fichier_existant=dossier+document.url
    document.motsCles+=" "+str(params.form.get('description'))
    if 'fichiers[]' not in params.files: # on verifie si l'url contient des fichier et on les recupere
        return {"success":False}
    fichiers  = params.files.getlist('fichiers[]')
    for file in fichiers: # pour chaque fichier on crée un document, on udpload le fichier puis on enrégistre le document
            if file:
                try:
                    fichier_temporaire=os.path.join(dossier_temporaire,file.filename)
                    file.save(fichier_temporaire) #copie du fichier vers dossier temporaire
                    #on créé un objet merger auquel on joint le fichier existant et le fichier temporaire ensuite on crée un nouveau pdf à partir des deux
                    merger = PdfFileMerger(strict=False)
                    open_file_tempo=open(fichier_temporaire, 'rb')
                    merger.append(PdfFileReader(open(chemin_fichier_existant, 'rb')))
                    merger.append(PdfFileReader(open_file_tempo))
                    merger.write(chemin_fichier_existant)
                    open_file_tempo.close()
                    merger.close()
                    #on supprime le fichier temporaire et on enregistre la trace
                    os.remove(fichier_temporaire)
                    document.trace+=" La pièce "+file.filename+" a été jointe au document ce "+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+"<br/>"
                except Exception as e:
                    save_trace(params.form,f"Erreur Ajout de pièce jointe au  document <b>{str(e)}</b>", "MODIFICATION DOCUMENT")
    
    db.session.merge(document)
    try:
        db.session.commit()
    except Exception as e:
        save_trace(params.form,f"Erreur modification document <b>{str(e)}</b>", "MODIFICATION DOCUMENT")
        return {'success': False}
    response_object = {
        'success': True
    }
    return response_object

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
    return response_object

def QRCode(params):
    le_Conteneur=db.session.query(Conteneur).filter_by(id=params.get("id")).first()
    if le_Conteneur:
        documents=le_Conteneur.document_collection
        qrValeur="Conteneur "+str(le_Conteneur.positionDansCompartiment)+" "+le_Conteneur.type+" "+le_Conteneur.code+"\n\r"
        qrValeur+="CONTENU :\n\r"
        i=1
        for doc in documents:
            qrValeur+=str(i)+". "+doc.nom+"\n\r"
            i=i+1
        UPLOAD_FOLDER = Parametre(code="P4").get_valeur()
        try:
            if not os.path.isdir(UPLOAD_FOLDER):#création du repertoire de chargement des fichiers s'il n'existe pas
                os.mkdir(UPLOAD_FOLDER,0o777)
            #creation du QR en png
            qrcodePNG = qrcode.make(qrValeur)
            qrcodePNG.save(UPLOAD_FOLDER+le_Conteneur.code+'.png')
            #Convertion en pdf 
            qrcodePDF = Image.open(UPLOAD_FOLDER+le_Conteneur.code+'.png')
            qrcodePDF_editable = ImageDraw.Draw(qrcodePDF)
            #ajout du code du conteneur à l'image
            qrcodePDF_editable.text((160,5), le_Conteneur.code, ("black"), font=ImageFont.load_default())
            qrcodePDF.convert('RGB').save(UPLOAD_FOLDER+le_Conteneur.code+'.pdf')
        except Exception as e:
            save_trace(params,f"Erreur génération QR code <b>{str(e)}</b>", "GENERATION QR CODE")
    return  {"success":True}

def QRCodeParLot():
    les_conteneur=db.session.query(Conteneur).all()
    if(les_conteneur):
        UPLOAD_FOLDER = Parametre(code="P4").get_valeur()
        OUT_FOLDER = Parametre(code="P5").get_valeur()
        try:
            if not os.path.isdir(UPLOAD_FOLDER):#création du repertoire de chargement des fichiers s'il n'existe pas
                os.mkdir(UPLOAD_FOLDER,0o777)
        except Exception as e:
            {"success":False}

        docWord = Doc()
        qrValeur=""
        for le_Conteneur in les_conteneur:
            documents=le_Conteneur.document_collection
            qrValeur="Conteneur "+str(le_Conteneur.positionDansCompartiment)+" "+str(le_Conteneur.type)+" "+str(le_Conteneur.code)+"\n\r"
            qrValeur+="CONTENU :\n\r"
            i=1
            for doc in documents:
                qrValeur+=str(i)+". "+str(doc.nom)+"\n\r"
                i=i+1
           
            try:
                p = docWord.add_paragraph("-------------  ")
                p.add_run(le_Conteneur.code).bold = True

                #creation du QR en png
                qrcodePNG = qrcode.make(qrValeur)
                qrcodePNG.save(UPLOAD_FOLDER+le_Conteneur.code+'.png')
                docWord.add_picture(UPLOAD_FOLDER+le_Conteneur.code+'.png', width=Inches(3.25))
               
            except Exception as e:
                print(e)  
        docWord.save(OUT_FOLDER+'qrcode de conteneur.docx')
    return  {"success":True}

def DownloadQRCode(params):
    return send_from_directory(Parametre(code="P4").get_valeur(),params.get("nom"), as_attachment=False)

def AidesDocument(params): #permet d'afficher l'aide aux utilisateurs
    nom_fichier = params.get("nom")
    return send_from_directory(Parametre(code="P9").get_valeur() ,nom_fichier, as_attachment=False)

#fonctions pour react js
def get_le_plan_classementReact(params):

    typeDocuments=db.session.query(TypeDocument).all()
    menu = []
    
    for typeDoc in typeDocuments:
        if(typeDoc.id!=1):

            data={"id":typeDoc.id,"code":typeDoc.code,"nom":typeDoc.nom,"codeDroit":typeDoc.codeDroit}
            element={}
            element["label"] = typeDoc.code + ' : ' + typeDoc.nom
            element["data"]= data
            element["key"] = str(typeDoc.id)
            element["icon"]= "pi pi-folder"
            element["children"]=[]
            element["children"]=getLeSousTypeDocuments(typeDoc,data,element["children"])
            menu.append(element)

    return jsonify(menu)

def getLeSousTypeDocuments(typeDoc,data,element):
    for std in typeDoc.soustypedocument_collection:
        sousTypes=std.soustypedocument_collection
        if(sousTypes):
            if(not std.sousTypeDocument_id):
                elementSous={}
                elementSous["label"]= std.code + ' : '+std.nom
                elementSous["data"]= data
                elementSous["key"]=str(data["id"])+"_"+str(std.id)
                elementSous["icon"]= "pi pi-folder"
                elementSous["children"]=[]
                elementSous["children"] = getLeSousSousTypeDocuments(std,data,elementSous["children"] )
                element.append(elementSous)

    return element

def getLeSousSousTypeDocuments(sstd,data,elementSous):
    for std in sstd.soustypedocument_collection:
        sousTypes=std.soustypedocument_collection
        typedoc_id=None
        if(std.typedocument):
            typedoc_id=std.typedocument.id
        if(sousTypes):
            elementSousSous={}
            elementSousSous["label" ] = std.code + ' : '+std.nom
            elementSousSous["key"]=str(data["id"])+"_"+str(std.id)
            elementSousSous["icon"]= "pi pi-file-import"
            elementSousSous["data"]= data
            elementSousSous["children"] =[]
            elementSousSous["children"]    =getLeSousSousTypeDocuments(std,data,elementSousSous['children'])
            elementSous.append(elementSousSous)
        else:
             elementSous.append(
                    {
                        "label" : std.code + ' : '+std.nom,
                        "data":data,
                        "key":str(data["id"])+"_"+str(std.id),
                        "icon":"pi pi-fw pi-file",
                        "typeDocumentId" : typedoc_id,
                        "sousTypeDocumentId" : std.id
                        
                    }
                ) 

    return elementSous  
 

def _collect_sous_type_for_excel(std, level, rows):
    rows.append({"level": level, "code": std.code, "nom": std.nom})
    for child in std.soustypedocument_collection:
        _collect_sous_type_for_excel(child, level + 1, rows)


def generate_plan_classement_excel(params):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment

    FONT = "Times New Roman"

    rows = []
    typeDocuments = db.session.query(TypeDocument).all()
    for typeDoc in typeDocuments:
        if typeDoc.id == 1:
            continue
        rows.append({"level": 0, "code": typeDoc.code, "nom": typeDoc.nom})
        for std in typeDoc.soustypedocument_collection:
            if not std.sousTypeDocument_id:
                _collect_sous_type_for_excel(std, 1, rows)

    wb = Workbook()
    ws = wb.active
    ws.title = "Plan de Classement"

    fill_serie = PatternFill(patternType="solid", fgColor="FFA8D08D")
    fill_serie_nom = PatternFill(patternType="solid", fgColor="FFD9E2F3")
    fill_sous_serie = PatternFill(patternType="solid", fgColor="FF70AD47")
    fill_sous_sous = PatternFill(patternType="solid", fgColor="FFE2EFDA")
    fill_dossier_code = PatternFill(patternType="solid", fgColor="FFFFFF00")
    fill_dossier_nom = PatternFill(patternType="solid", fgColor="FF70AD47")
    fill_header_a = PatternFill(patternType="solid", fgColor="FF7F6000")
    fill_header_b = PatternFill(patternType="solid", fgColor="FFBF9000")
    fill_header_c = PatternFill(patternType="solid", fgColor="FFFFD965")
    fill_header_d = PatternFill(patternType="solid", fgColor="FFFFE598")

    f_title = Font(name=FONT, size=18, bold=True)
    f_header = Font(name=FONT, size=18, bold=True)
    f_serie_code = Font(name=FONT, size=18, bold=True)
    f_serie_nom = Font(name=FONT, size=24, bold=True)
    f_sous_code = Font(name=FONT, size=18, bold=True)
    f_sous_nom = Font(name=FONT, size=14)
    f_ss_code = Font(name=FONT, size=14, bold=True)
    f_ss_nom = Font(name=FONT, size=14)
    f_dos_code = Font(name=FONT, size=14, bold=True)
    f_dos_nom = Font(name=FONT, size=14)

    a_center = Alignment(horizontal="center", vertical="center", wrap_text=True)
    a_left = Alignment(horizontal="left", vertical="center", wrap_text=True)
    a_right = Alignment(horizontal="right", vertical="center", wrap_text=True)

    ws.column_dimensions["A"].width = 12
    ws.column_dimensions["B"].width = 31
    ws.column_dimensions["C"].width = 66
    ws.column_dimensions["D"].width = 56

    ws.merge_cells("A2:D2")
    c = ws.cell(row=2, column=1, value=" DETAIL DU PLAN DE CLASSEMENT DES ARCHIVES")
    c.font = f_title
    c.alignment = a_center
    ws.row_dimensions[2].height = 30

    for col, text, fill in [
        (1, "SÉRIES", fill_header_a),
        (2, "SOUS SÉRIES", fill_header_b),
        (3, "SOUS SOUS SÉRIES", fill_header_c),
        (4, "DOSSIERS/BOÎTES/CLASSEURS", fill_header_d),
    ]:
        c = ws.cell(row=4, column=col, value=text)
        c.font = f_header
        c.fill = fill
        c.alignment = a_center
    ws.row_dimensions[4].height = 30

    current_row = 5
    for row_data in rows:
        level = row_data["level"]
        code = row_data["code"]
        nom = row_data["nom"]

        if level == 0:
            c = ws.cell(row=current_row, column=1, value=code)
            c.font = f_serie_code
            c.fill = fill_serie
            c.alignment = a_center
            ws.merge_cells(start_row=current_row, start_column=2, end_row=current_row, end_column=4)
            c = ws.cell(row=current_row, column=2, value=nom)
            c.font = f_serie_nom
            c.fill = fill_serie_nom
            c.alignment = a_left
            for col in range(3, 5):
                ws.cell(row=current_row, column=col).fill = fill_serie_nom
            ws.row_dimensions[current_row].height = 45

        elif level == 1:
            c = ws.cell(row=current_row, column=1, value=code)
            c.font = f_sous_code
            c.fill = fill_serie
            c.alignment = a_right
            c = ws.cell(row=current_row, column=2, value=nom)
            c.font = f_sous_nom
            c.fill = fill_sous_serie
            c.alignment = a_left
            for col in range(3, 5):
                ws.cell(row=current_row, column=col).fill = fill_sous_serie
            ws.row_dimensions[current_row].height = 30

        elif level == 2:
            ws.cell(row=current_row, column=1).fill = fill_serie
            c = ws.cell(row=current_row, column=2, value=code)
            c.font = f_ss_code
            c.fill = fill_sous_sous
            c.alignment = a_right
            c = ws.cell(row=current_row, column=3, value=nom)
            c.font = f_ss_nom
            c.fill = fill_sous_sous
            c.alignment = a_left
            ws.row_dimensions[current_row].height = 25

        else:
            ws.cell(row=current_row, column=1).fill = fill_serie
            c = ws.cell(row=current_row, column=3, value=code)
            c.font = f_dos_code
            c.fill = fill_dossier_code
            c.alignment = a_right
            c = ws.cell(row=current_row, column=4, value=nom)
            c.font = f_dos_nom
            c.fill = fill_dossier_nom
            c.alignment = a_left
            ws.row_dimensions[current_row].height = 25

        current_row += 1

    output = BytesIO()
    wb.save(output)
    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name="Plan_Classement.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )




#fonctions pour extjs
def get_plan_classement(params):

    typeDocuments=db.session.query(TypeDocument).all()
    menu = {}
    menu['expanded'] = True
    menu['text']       = 'LES TYPES DE DOCUMENTS'
    menu["children"]   = []
    
    for typeDoc in typeDocuments:
        if(typeDoc.id!=1):
            element={}
            element["text"] = typeDoc.code + ' : ' + typeDoc.nom
            element["qtip"]= typeDoc.nom
            element["codeDroit"]= typeDoc.codeDroit
            element["expanded"]= False
            element["leaf"]                = False
            element["typeDocumentId"]      = typeDoc.id
            element["sousTypeDocumentId"]  = None
            element["children"]=[]
            element["children"]=getSousTypeDocuments(typeDoc,element["children"])
            menu["children"].append(element)


    return jsonify({"root":menu})


def getSousTypeDocuments(typeDoc,element):
    for std in typeDoc.soustypedocument_collection:
        sousTypes=std.soustypedocument_collection
        if(sousTypes):
            if(not std.sousTypeDocument_id):
                elementSous={}
                elementSous["text"]= std.code + ' : '+std.nom
                elementSous["qtip"]= std.nom
                elementSous["codeDroit"]= std.codeDroit
                elementSous["expanded"] =False
                elementSous["leaf"] = False
                elementSous["typeDocumentId"]= typeDoc.id
                elementSous["sousTypeDocumentId"]  = std.id
                elementSous["children"]=[]
                elementSous["children"] = getSousSousTypeDocuments(std,elementSous["children"] )
                element.append(elementSous)

    return element

def getSousSousTypeDocuments(sstd,elementSous):
    for std in sstd.soustypedocument_collection:
        sousTypes=std.soustypedocument_collection
        typedoc_id=None
        if(std.typedocument):
            typedoc_id=std.typedocument.id
        if(sousTypes):
            elementSousSous={}
            elementSousSous["text" ] = std.code + ' : '+std.nom
            elementSousSous["qtip"]= std.nom
            elementSousSous["expanded"] = False
            elementSousSous["leaf"]   = False
            elementSousSous["codeDroit"]  = std.codeDroit
            elementSousSous["typeDocumentId"]   = typedoc_id
            elementSousSous["sousTypeDocumentId"]  = std.id
            elementSousSous["children"] =[]
            elementSousSous["children"]    =getSousSousTypeDocuments(std,elementSousSous['children'])
            elementSous.append(elementSousSous)
        else:
             elementSous.append(
                    {
                        "text" : std.code + ' : '+std.nom,
                        "leaf" : True,
                        "qtip":std.nom,
                        "codeDroit" : std.codeDroit,
                        "typeDocumentId" : typedoc_id,
                        "sousTypeDocumentId" : std.id
                    }
                ) 

    return elementSous           

def reconditionner_documents(params): #changer de conteneur au document pour archive
    
    utilisateurId=params.get("utilisateurId")
    conteneurId=params.get("conteneurId")

    utilisateur=db.session.query(Utilisateur).filter_by(id=utilisateurId).first()


    for idc in params.get("ids").split(','):
        type_id=idc.split('_')
        le_courrier=None
        if(type_id[0]=="A"):
            le_courrier=db.session.query(CourrierArrivee).filter_by(id=type_id[1]).first()
        else:
            le_courrier=db.session.query(CourrierDepart).filter_by(id=type_id[1]).first()
        le_courrier.conteneur_id=int(conteneurId)
        

        separationCommentaire=le_courrier.trace.split("- ACTIONS SUR LE COURRIER -</div></center><br/><br/>")
        if(len(separationCommentaire)>1):
            le_courrier.trace=separationCommentaire[0]+"- ACTIONS SUR LE COURRIER -</div></center><br/><br/>"+\
           '<b>- Le '+datetime.now().strftime('%d/%m/%Y à %H:%M:%S - ')+'</b>Reconditionné par <font color="#256FBC">'+utilisateur.getNoms()+'</font>.<br/><br/>' +separationCommentaire[1]
        else:
            le_courrier.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y à %H:%M:%S - ')+'</b>Reconditionné par <font color="#256FBC">'+utilisateur.getNoms()+'</font>.<br/><br/>'
        save_changes(le_courrier)
        
    return {"success":True}

def deleteConteneur(params):
    le_Cconteneur=db.session.query(Cconteneur).filter_by(id=params.get("id")).first()
    ok=True
    for courrier in le_Cconteneur.courrierarrivee_collection:
        if(courrier.conteneur):
            break
        else:
            ok=False
    for courrier in le_Cconteneur.courrierdepart_collection:
        if(courrier.conteneur):
            break
        else:
            ok=False
    
    if(ok):
        le_Cconteneur.etat="RECONDITIONNE"
        save_changes(le_Cconteneur)
    return {"success":ok}


def save_trace(params,description,action):#permet d'enregistre un element dans la table trace pour le log
    currentdate=datetime.now()
    current_user="Inconnu"
    if(params.get("lastUserId")):
        current_user=db.session.query(Utilisateur).filter_by(id=params.get("lastUserId")).first().getNoms()
    new_trace=Trace(dateEnregistrement=currentdate.strftime('%d/%m/%Y'),par=current_user,\
    heureEnregistrement=currentdate.strftime('%H:%M:%S'),description=description,\
    action_=action)
    save_changes(new_trace)

def save_changes(data):
    db.session.merge(data)
    db.session.commit()