#GedService regroupe tous les services génériques du package Ged qui sont utilisés dans l'application. Ces services retounent des json qui sont exploités par le front
#Les services GEC font référence à tout traitement en dehors des CRUD de GenericService.py, qui sont fait sur les meubles, etagères, compartiments, conteneurs,documents
# les CRUD concernant les courrier sont directements traités ici
from datetime import datetime
import io
from xmlrpc.client import DateTime
from app.main import  db
from app.main.models.ged.conteneur import Conteneur
from flask import jsonify, make_response, redirect,request, send_from_directory,send_file
from sqlalchemy import text, true
import pymysql
from sqlalchemy import exc
import os
import shutil
import pdfplumber
import hashlib
import   copy
from PyPDF2 import PdfFileReader,PdfFileWriter,PdfFileMerger 
from PIL import Image, ImageFont, ImageDraw
from pyzbar import pyzbar
from pdf2image import convert_from_path, convert_from_bytes
from io import BytesIO
import qrcode
from docx import Document as Doc
from docx.shared import Pt,Inches
from email.header import decode_header
from werkzeug.utils import secure_filename
""" from O365 import Account """
from app.main.models.GenericSchema import GenericSchema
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
from app.main.models.gec.piece_jointe import PieceJointe  
from app.main.models.generic.parametre import Parametre
from app.main.models.generic.trace import Trace
from app.main.models.generic.utilisateur import Utilisateur
from app.main.models.generic.groupe import Groupe




def save_courrier(params):
    """ print("eeeeeeeeeeeeeeeeeee")
    print(params) """

    laDate=datetime.now()
    annee=laDate.year
    utilisateur_id=params.get("utilisateur_id")
    la_classe=params.get("classe")
    posteEnregistrement=db.session.query(PosteEnregistrement).filter_by(id=params.get("posteEnregistrement_id")).first()
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=utilisateur_id).first()
    typeCourrier=None
    sousTypeCourrier=None
    courrier=None
    courrier_schema=None

    if(la_classe=="gec.CourrierArrivee"):
        courrier=CourrierArrivee()
        typeCourrier=db.session.query(TypeCourrierArrivee).filter_by(id=params.get("typeCourrierArrivee_id")).first()
        sousTypeCourrier=db.session.query(SousTypeCourrierArrivee).filter_by(id=params.get("sousTypeCourrierArrivee_id")).first()
        typeCourrier.incrementCourrierArrivee+=1
        posteEnregistrement.incrementArrivee+=1
        courrier.reference =""
        
    else:
        courrier=CourrierDepart()
        typeCourrier=db.session.query(TypeCourrierDepart).filter_by(id=params.get("typeCourrierDepart_id")).first()
        sousTypeCourrier=db.session.query(SousTypeCourrierDepart).filter_by(id=params.get("sousTypeCourrierDepart_id")).first()
        typeCourrier.incrementCourrierDepart+=1
        posteEnregistrement.incrementDepart+=1

        
        

    courrier.ouvertPar="-"
    courrier.priorite="NORMAL"
    courrier.repertoire=laDate.strftime('%Y%m%d')
    courrier.piecesJointes="-"
    courrier.numerise=False
    courrier.etat="NOUVEAU"

    #ajout des attribut venant de l'url
    courrier=set_instance_attribut(params,courrier,true)
    #ajout des attribut calculé
    if(not courrier.nombrePages):
        courrier.nombrePages=1

    if(la_classe=="gec.CourrierDepart"):
        if(courrier.statut=="PROJET"):
            courrier.reference="/"+str(annee)+"/PROJET"
        else:
            if(sousTypeCourrier.code=="CDE-CSPS"):
                courrier.reference ="/"+str(annee)+"/CSPS"
            elif (sousTypeCourrier.code=="CDE-PCM"):
                courrier.reference ="/"+str(annee)+ "/"+Parametre(code="P11").get_valeur()
            else:
                courrier.reference ="/"+str(annee)+"/SE"

    courrier.codeDroitConsultation=typeCourrier.codeDroitConsultation
    courrier.lesConcernes="-"+utilisateur_id+"-"
    
    courrier.dateEnregistrement=laDate.strftime('%d/%m/%Y')
    courrier.heureEnregistrement=laDate.strftime('%H:%M:%S')
    courrier.dureeDeVie=typeCourrier.dureeDeVie
    courrier.url=laDate.strftime('%Y%m%d/%H%M%S')+'U'+utilisateur_id
    courrier.trace ='<center><div class="traceAnnotation">- ANNOTATIONS SUR LE COURRIER -</div></center><br/>'\
     '<div class="tracePoint">...</div><br/>'\
    '<br/><center>----------------------------</center><br/>'\
        '<center><div class="traceComment">- COMMENTAIRES SUR LE COURRIER -</div></center><br/>'\
        '<div class="tracePoint">...</div><br/><br/>'\
        '<center><div class="traceAction">- ACTIONS SUR LE COURRIER -</div></center><br/><br/>'\
    '<b>- Le '+laDate.strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> '+typeCourrier.nom.replace('<br/><br/>',' ')+' : '+sousTypeCourrier.nom+\
        ' </font> enregistré par <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>..<br/><br/>'
  

    try:
        db.session.add(courrier)
        db.session.commit()
        save_changes(posteEnregistrement)
        save_changes(typeCourrier)
        if(la_classe=="gec.CourrierArrivee"):
            l_utilisateur.instanceCourrierArrivee+=str(courrier.id)+'-'
            #definition de la signature d'ouverture du courrier
            if(courrier.ouvrablePar=="1" or courrier.ouvrablePar==True):
                courrier.ouvrablePar=hashlib.md5((l_utilisateur.civilite+l_utilisateur.nom+l_utilisateur.prenoms+courrier.reference).encode()).hexdigest().upper()
            else:
                courrier.ouvrablePar=''
            courrier_schema=GenericSchema(CourrierArrivee).add_schema().Schema(many=False)
        else:
            l_utilisateur.instanceCourrierDepart+=str(courrier.id)+'-'
            courrier_schema=GenericSchema(CourrierDepart).add_schema().Schema(many=False)
        
        save_changes(l_utilisateur)
        save_changes(courrier)
        
        response_object = {'success': True,
            'data':courrier_schema.dump(courrier),
            'message': 'Enregistrement effectué avec succès.'}
    except pymysql.err.IntegrityError as e:
        response_object ={"success":False}
        db.session.rollback()
    except exc.IntegrityError as e:
        response_object ={"success":False}
        db.session.rollback()
    except Exception as e:
        response_object ={"success":False}
        db.session.rollback()
    

    return response_object


def update_courrier(params):
    """ print("TTTTTTTTTTTTTTTTT")
    print(params) """
    la_classe=params.get("classe")
    le_courrier=None
    if(la_classe=="gec.CourrierArrivee"):
        le_courrier=db.session.query(CourrierArrivee).filter_by(id=params.get("id")).first()
    else:
        le_courrier=db.session.query(CourrierDepart).filter_by(id=params.get("id")).first()
    
    if le_courrier:
        ancien_courrier=copy.deepcopy (le_courrier)
        l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("utilisateur_id")).first()
        majCourrier=""
        for p in params:
            valeur=params.get(p)
        
            if(p not in ['lesConcernes', 'acteurs', 'ouvertPar', 'priorite', 'numerise','codeOuvertureDuCourrierXxx','courrierArrivee_id',\
                'piecesJointes','classe','lastUserId','cconteneur_id','conteneur_id','expireDans','estOuvertPar','estCloture',\
                    "typeCourrierArrivee_id","physique","ouvrablePar"]):
                if(not (str(valeur) == str(getattr(ancien_courrier,p)))):
                    majCourrier+= '<b>'+p+'</b> : '+str(getattr(le_courrier,p))+' -> '+str(valeur)+'<br/>'
            
            if(params.get(p)=='true'):
                valeur=1
            elif(params.get(p)=='false'):
                valeur=0
            elif(params.get(p)==''):
                valeur=None  
            setattr(le_courrier,p,valeur)
            
    
        separationCommentaire=le_courrier.trace.split("- ACTIONS SUR LE COURRIER -</div></center><br/><br/>")
        
        if(len(separationCommentaire)>1):
            le_courrier.trace=separationCommentaire[0]+"- ACTIONS SUR LE COURRIER -</div></center><br/><br/>"+'<br/>- <b>Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b>'+\
            ', <font color="red"> Courrier</font></b> modifié par <font color="#256FBC">'+l_utilisateur.getNoms()+\
            '</font>.<br/><u>Modifications Effectuées</u> :<br/>'+majCourrier+'<br/><br/>' +separationCommentaire[1]
        else:
            le_courrier.trace+='<br/>- <b>Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b>'+\
            ', <font color="red"> Courrier</font></b> modifié par <font color="#256FBC">'+l_utilisateur.getNoms()+\
            '</font>.<br/><u>Modifications Effectuées</u> :<br/>'+majCourrier+'<br/><br/>'

        
        
        #definition de la signature d'ouverture du courrier
        if(la_classe=="gec.CourrierArrivee"):
            if(le_courrier.ouvrablePar=="1" or le_courrier.ouvrablePar==True):
                le_courrier.ouvrablePar=hashlib.md5((l_utilisateur.civilite+l_utilisateur.nom+l_utilisateur.prenoms+le_courrier.reference).encode()).hexdigest().upper()
            else:
                le_courrier.ouvrablePar=''       

        db.session.add(le_courrier)
        try:
            db.session.commit()
            save_trace(params,f"Modification <b>{le_courrier}</b>", "MODIFICATION COURRIER ARRIVE")
        except Exception as e:
            save_trace(params,f"Erreur modification document <b>{str(e)}</b>", "MODIFICATION COURRIER ARRIVE")
            return {'success': False}

    return {"success":True}

def generer_reference(params):
    codeSousType=params.get("codeSousType")
    courrier_id=params.get("courrier_id")
    sousType_id=params.get("sousType_id")
    lareference=""
    courrier_schema=GenericSchema(CourrierArrivee).add_schema().Schema(many=False)
    response_object = {'success': True}
    annee=datetime.now().year
    if(codeSousType=="CDE-CSPS"):
        lareference ="/"+str(annee)+"/CSPS"
    elif (codeSousType=="CDE-PCM"):
        lareference ="/"+str(annee)+ "/"+Parametre(code="P11").get_valeur()
    else:
        lareference ="/"+str(annee)+"/SE"


    try:
        courrier=db.session.execute("CALL psGenerateReferenceDepart("+courrier_id+","+sousType_id+",'"+lareference +"')").first()
        db.session.commit()
        response_object = {'success': True, 'data':courrier_schema.dump(courrier)}
    except:
        response_object = {'success': False}
    

    return response_object


def getCloturerCourriers(params):
    #les element du front
    la_classe=params.get("classe")
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("idUtilisateur")).first()
    ids=params.get("ids")
    
    for idCourrier in ids.split(','):
        le_courrier=None
        if(la_classe=="gec.CourrierArrivee"):
            le_courrier=db.session.query(CourrierArrivee).filter_by(id=idCourrier).first()
            users_arrivee=db.session.query(Utilisateur).from_statement(text("SELECT * FROM \
            generic_utilisateur WHERE instanceCourrierArrivee LIKE '%-"+idCourrier+"-%'" )).all()
            for user in users_arrivee:
                user.instanceCourrierArrivee=user.instanceCourrierArrivee.replace('-'+str(le_courrier.id)+'-', '-')
                save_changes(user)
        else:
            le_courrier=db.session.query(CourrierDepart).filter_by(id=idCourrier).first()
            users_depart=db.session.query(Utilisateur).from_statement(text("SELECT * FROM \
            generic_utilisateur WHERE instanceCourrierDepart LIKE '%-"+idCourrier+"-%'" )).all()
            for user in users_depart:
                user.instanceCourrierDepart=user.instanceCourrierDepart.replace('-'+str(le_courrier.id)+'-', '-')
                save_changes(user)
        le_courrier.cloture=1
        
        
        separationCommentaire=le_courrier.trace.split("- ACTIONS SUR LE COURRIER -</div></center><br/><br/>")
        if(len(separationCommentaire)>1):
            le_courrier.trace=separationCommentaire[0]+"- ACTIONS SUR LE COURRIER -</div></center><br/><br/>"+\
            '<br/>- <b>Le '+datetime.now().strftime('%d/%m/%Y à %H:%M:%S')+'</b>'+\
            'Clôturé par <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/>' +separationCommentaire[1]
        else:
            le_courrier.trace+='<br/>- <b>Le '+datetime.now().strftime('%d/%m/%Y à %H:%M:%S')+'</b>'+\
            'Clôturé par <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/>'


        save_changes(le_courrier)
    

    return {"success":True}

def getReactiverCourriers(params):
    #les element du front
    la_classe=params.get("classe")
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("idUtilisateur")).first()
    ids=params.get("ids")
    
    for idCourrier in ids.split(','):
        le_courrier=None
        if(la_classe=="gec.CourrierArrivee"):
            le_courrier=db.session.query(CourrierArrivee).filter_by(id=idCourrier).first()
        else:
            le_courrier=db.session.query(CourrierDepart).filter_by(id=idCourrier).first()           
        le_courrier.cloture=0
        

        separationCommentaire=le_courrier.trace.split("- ACTIONS SUR LE COURRIER -</div></center><br/><br/>")
        if(len(separationCommentaire)>1):
            le_courrier.trace=separationCommentaire[0]+"- ACTIONS SUR LE COURRIER -</div></center><br/><br/>"+\
            '<br/>- <b>Le '+datetime.now().strftime('%d/%m/%Y à %H:%M:%S')+'</b>'+\
            'Réactivé par <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/>' +separationCommentaire[1]
        else:
           le_courrier.trace+='<br/>- <b>Le '+datetime.now().strftime('%d/%m/%Y à %H:%M:%S')+'</b>'+\
        'Réactivé par <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/>'

        save_changes(le_courrier)
    

    return {"success":True}

def getMesCourriers(params):
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("idUtilisateur")).first()
    la_classe=params.get("classe")
    idsCourrier=""
    la_table=""
    if(la_classe=="gec.CourrierArrivee"):
        idsCourrier=(l_utilisateur.instanceCourrierArrivee.replace("-",",")[1:])[:-1]
        la_table="gec_courrier_arrivee"
    else:
        idsCourrier=(l_utilisateur.instanceCourrierDepart.replace("-",",")[1:])[:-1]
        la_table="gec_courrier_depart"
    
    if(idsCourrier==''):
        idsCourrier='0'
    requette="SELECT * FROM "+la_table+"  WHERE id IN ("+idsCourrier+") ORDER BY id DESC"
    requetteTotal = requette.replace("*","count(*) as total")
    db.session.expire_all()
    db.session.remove()
    results=[dict(ligne) for ligne in db.session.execute(requette)]

    return jsonify({"data":results,"total":db.session.execute(requetteTotal).first()[0]})


def setAnnotationCourrier(params):
    #recuperation des infos du front
    les_ids=params.get("idCourriers")
    la_classe=params.get("classe")
    annotation=params.get("annotation")
    dateEcheance=params.get("dateEcheance")
    commentaireAnnotation=params.get("commentaireAnnotation")
    commentaire=params.get("commentaire")
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("idUtilisateur")).first()
    
    
    le_courrier=None   
    #Annotation et ajout date echeance
    for l_id in les_ids.split(','):
        
        if(la_classe=="gec.CourrierArrivee"):
            le_courrier=db.session.query(CourrierArrivee).filter_by(id=l_id).first()
        else:
            le_courrier=db.session.query(CourrierDepart).filter_by(id=l_id).first()

        if(params.get("dateEcheance")!=""):
           le_courrier.dateEcheance=dateEcheance
        if 'CONFIDENTIEL' in annotation:
            le_courrier.priorite ="CONFIDENTIEL"
        les_annotation=""
        if(params.get("annotation")!=""):
            for l_annotation in annotation.split('-'):
                if 'URGENT' in l_annotation:
                    le_courrier.priorite ="URGENT"
                    les_annotation+='<center> <div class="traceUrgent">'+l_annotation+'</div></center><br/>'
                else:
                    les_annotation+='<center> <div class="traceConfid">'+l_annotation+'</div></center><br/>'

        if(params.get("commentaireAnnotation")!=""):
            les_annotation+='<br/><br/>- <b>Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b> '+\
            '<font color="red">Commentaire de l\'Annotation</font> :</b><br/>'+commentaireAnnotation+'<br/>Signé : <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'
        
        


        separationCommentaire=le_courrier.trace.split("- ANNOTATIONS SUR LE COURRIER -</div></center><br/>")
        if(len(separationCommentaire)>1):
            le_courrier.trace=separationCommentaire[0]+"- ANNOTATIONS SUR LE COURRIER -</div></center><br/>"+ les_annotation +separationCommentaire[1]
        else:
            le_courrier.trace=les_annotation+le_courrier.trace

        """ if(params.get("commentaire")):    
            le_courrier.trace+='<br/>- <b>Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b> '+\
            '<font color="red">Commentaire </font> :</b><br/>'+commentaire+'<br/>Signé : <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/><br/>' """
    
    if params.get("idGroupesCollaborateurs") or params.get("idCollaborateurs"):
        #transfert de courrier aux collabos
        setTransfererCourriers(params)
    
    le_courrier.etat="ANNOTE" 
    db.session.merge(le_courrier)
    try:
        db.session.commit()
    except Exception as e:
        #save_trace(params,f"Erreur modification courrier <b>{str(e)}</b>", "MODIFICATION COURRIER")
        return {'success': False}

    return {"success":True}

def set_Commenter_Courrier(params):
    #recuperation des infos du front
    les_ids=params.get("ids")
    la_classe=params.get("classe")
    annotation=params.get("annotation")
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("utilisateurId")).first()
    #Annotation et ajout date echeance
    for l_id in les_ids.split(','):
        le_courrier=None
        if(la_classe=="gec.CourrierArrivee"):
            le_courrier=db.session.query(CourrierArrivee).filter_by(id=l_id).first()
        else:
            le_courrier=db.session.query(CourrierDepart).filter_by(id=l_id).first()

        separationCommentaire=le_courrier.trace.split("- COMMENTAIRES SUR LE COURRIER -</div></center><br/>")
        if(len(separationCommentaire)>1):
            le_courrier.trace=separationCommentaire[0]+"- COMMENTAIRES SUR LE COURRIER -</div></center><br/>"+'<br/>- <b>Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b> '+\
                '<font color="red">Commentaire </font> :</b><br/>'+annotation+'<br/>Commenté par : <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'\
                +separationCommentaire[1]
        else:
            le_courrier.trace+='<br/>- <b>Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b> '+\
                '<font color="red">Commentaire </font> :</b><br/>'+annotation+'<br/>Commenté par : <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'
                
    db.session.merge(le_courrier)
    try:
        db.session.commit()
    except Exception as e:
        #save_trace(params,f"Erreur modification courrier <b>{str(e)}</b>", "MODIFICATION COURRIER")
        return {'success': False}

    return {"success":True,"laTrace":le_courrier.trace}

def setTransfererCourriers(params):
    #recuperation des infos du front
    la_classe=params.get("classe")
    idsMembres=[]
    idCourriers=params.get("idCourriers").split(',')

    idGroupesCollaborateurs=params.get("idGroupesCollaborateurs").split(',')
    idCollaborateurs=params.get("idCollaborateurs").split(',')
    idUtilisateur=params.get("idUtilisateur")

    l_utilisateur=db.session.query(Utilisateur).filter_by(id=idUtilisateur).first()
    #recuperation des id des membre à partir des groupes
    if(params.get("idGroupesCollaborateurs")!=""):
        for idgroupe in idGroupesCollaborateurs:
            le_groupe=db.session.query(Groupe).filter_by(id=idgroupe).first()
            if le_groupe:
                for user in le_groupe.utilisateur_collection:
                    idsMembres.append(str(user.id))
    #recuperation des id des membre issus des collaborateurs 
    if( params.get("idCollaborateurs")!=""):  
        idsMembres+=idCollaborateurs

    idsMembres=list(set(idsMembres)) # Elimination des doublons
    message = ''
    if(len(idsMembres)!=0):
        for idCourrier in idCourriers:
            le_courrier=None
            if(la_classe=="gec.CourrierArrivee"):
                le_courrier=db.session.query(CourrierArrivee).filter_by(id=idCourrier).first()
                if le_courrier:
                    l_utilisateur.instanceCourrierArrivee=l_utilisateur.instanceCourrierArrivee.replace('-'+str(le_courrier.id)+'-', '-')
            else:
                le_courrier=db.session.query(CourrierDepart).filter_by(id=idCourrier).first()
                if le_courrier:
                    l_utilisateur.instanceCourrierDepart=l_utilisateur.instanceCourrierDepart.replace('-'+str(le_courrier.id)+'-', '-')
            
            """ le_courrier.etat="TRANSFERE" """ 
            message += transfererA(le_courrier,idsMembres, l_utilisateur,la_classe) + '<br/>'
    
    total=0
    if(idUtilisateur not in idsMembres):
        total=len(idsMembres)

    
    return  {"success":True,'message' : 'COURRIER(S) ['+params.get("idCourriers")+'] TRANSFERE(S) AVEC SUCCES', 'total' : total}   


def transfererA(le_courrier,idsMembres, l_utilisateur,la_classe):
    
    newConcernes='-'.join(idsMembres)+'-' # transformation du tableau idsMembre en string avec séparateur-
    newConcernes+=le_courrier.lesConcernes # ajout des ancien concernés
    newConcernes=list(set(newConcernes.split('-'))) #elimination des doublons
    newConcernes='-'.join(newConcernes)+'-' #conversion en string
    le_courrier.lesConcernes=newConcernes     
    destinataires = '<br/> '
    for idMembre in idsMembres:# on ajoute l'id du courrier aux instancecourrier des membres collaborateur
        if (idMembre!=str(l_utilisateur.id)):
            membre=db.session.query(Utilisateur).filter_by(id=idMembre).first()
            if membre:
                if(la_classe=="gec.CourrierArrivee"):
                    if('-'+str(le_courrier.id)+'-' not in membre.instanceCourrierArrivee):
                        membre.instanceCourrierArrivee+=str(le_courrier.id)+'-'
                else:
                    if('-'+str(le_courrier.id)+'-' not in membre.instanceCourrierDepart):
                        membre.instanceCourrierDepart+=str(le_courrier.id)+'-'
                
                """ destinataires += membre.getNoms()+'  <a href="#">'+\
                '<font color="red">[ Annuler ]</font><font color="white">:'+str(membre.id)+':'+\
                str(l_utilisateur.id)+':'+datetime.now().strftime('%d%m%Y%H%M%S')+'</font></a><br/> ' """
                destinataires += ' > '+membre.getNoms()+'<font color="white">:'+str(membre.id)+':'+\
                str(l_utilisateur.id)+':'+datetime.now().strftime('%d%m%Y%H%M%S')+'</font>  <br/> '

                save_changes(membre)
        

    separationCommentaire=le_courrier.trace.split("- ACTIONS SUR LE COURRIER -</div></center><br/><br/>")
    if(len(separationCommentaire)>1):
        le_courrier.trace=separationCommentaire[0]+"- ACTIONS SUR LE COURRIER -</div></center><br/><br/>"+\
        '<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+' - </b> Transféré à :'+destinataires+\
        '<br/>Par <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/><br/>' +separationCommentaire[1]
    else:
        le_courrier.trace 	+= '<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+' - </b> Transféré à :'+destinataires+\
        '<br/>Par <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'
        
    save_changes(le_courrier)
    save_changes(l_utilisateur)

    return 'Courrier <b>N°'+str(le_courrier.id) + '</b> transféré avec succès.'
#les conteneurs du bureau
def  conteneursBureau(params):
    requete = "select * from vue_gec_cconteneur where idBureau = " + params.get("idBureau") +\
         " AND type like '%"+params.get("type")+"%' AND etat = 'COURANT' AND natureContenu = '"+params.get("natureContenu")+"'"
    try:
        results=[dict(ligne) for ligne in db.session.execute(requete)]
    except Exception as e:
        return {"success":False}

    return jsonify({"success":True,"data":results})

#les conteneurs qui ne sont pas plein
def  conteneursNomPlein(params):
    requete = "select * from gec_casier where idBureau = " + params.get("idBureau") +\
         " and prochainePositionLibre <= capacite "
    try:
        results=[dict(ligne) for ligne in db.session.execute(requete)]
    except Exception as e:
        return {"success":False}

    return jsonify({"success":True,"data":results})

def  archiver_courrier(params):
    #informations du front
    classe=params.get("classe")
    conteneurId=params.get("conteneurId")
    utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("utilisateurId")).first()
    for idc in params.get("ids").split(','):
        le_courrier=None
        if(classe=="gec.CourrierArrivee"):
            le_courrier=db.session.query(CourrierArrivee).filter_by(id=idc).first()
            #utilisateur.instanceCourrierArrivee=utilisateur.instanceCourrierArrivee.replace('-'+str(le_courrier.id)+'-', '-')
        else:
            le_courrier=db.session.query(CourrierDepart).filter_by(id=idc).first()
            #utilisateur.instanceCourrierDepart=utilisateur.instanceCourrierDepart.replace('-'+str(le_courrier.id)+'-', '-')
        if(le_courrier):
            le_courrier.cconteneur_id=int(conteneurId)
            
            

            separationCommentaire=le_courrier.trace.split("- ACTIONS SUR LE COURRIER -</div></center><br/><br/>")
            if(len(separationCommentaire)>1):
                le_courrier.trace=separationCommentaire[0]+"- ACTIONS SUR LE COURRIER -</div></center><br/><br/>"+\
            '<b>- Le '+datetime.now().strftime('%d/%m/%Y à %H:%M:%S')+' -</b>Archivé par <font color="#256FBC">'+utilisateur.getNoms()+'</font>.<br/><br/>' +separationCommentaire[1]
            else:
                le_courrier.trace+= '<b>- Le '+datetime.now().strftime('%d/%m/%Y à %H:%M:%S')+' -</b>Archivé par <font color="#256FBC">'+utilisateur.getNoms()+'</font>.<br/><br/>'

            db.session.merge(le_courrier)
            db.session.merge(utilisateur)
    try:
        db.session.commit()
    except Exception as e:
        return {"success":False}

    return jsonify({"success":True})

def  liberer_ourriers(params):
    #informations du front
    classe=params.get("classe")
    utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("idUtilisateur")).first()
    for idc in params.get("ids").split(','):
        if(classe=="gec.CourrierArrivee"):
            utilisateur.instanceCourrierArrivee=utilisateur.instanceCourrierArrivee.replace('-'+idc+'-', '-')
        else:
            utilisateur.instanceCourrierDepart=utilisateur.instanceCourrierDepart.replace('-'+idc+'-', '-')
        
        db.session.merge(utilisateur)
    try:
        db.session.commit()
    except Exception as e:
        return {"success":False}

    return jsonify({"success":True})


def  retirer_courriers(params):
    """ print("aaaaaaaaaaaaaaaaaaa")
    print(params) """
    #les element du front
    la_classe=params.get("classe")
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("idUtilisateur")).first()
    ids=params.get("idCourriers")
    total=0
    for idCourrier in ids.split(','):#pour chaque courrier on récupere les utilisateurs chez qui il existe et on leur retire dans leur instance 
        le_courrier=None
        if(la_classe=="gec.CourrierArrivee"):
            le_courrier=db.session.query(CourrierArrivee).filter_by(id=idCourrier).first()
            if(params.get("idConcerne")):
                user=db.session.query(Utilisateur).filter_by(id=params.get("idConcerne")).first()
                user.instanceCourrierArrivee=user.instanceCourrierArrivee.replace('-'+str(le_courrier.id)+'-', '-')
                save_changes(user)
            else:
                users_arrivee=db.session.query(Utilisateur).from_statement(text("SELECT * FROM \
                generic_utilisateur WHERE instanceCourrierArrivee LIKE '%-"+idCourrier+"-%'" )).all()
                for user in users_arrivee:
                    user.instanceCourrierArrivee=user.instanceCourrierArrivee.replace('-'+str(le_courrier.id)+'-', '-')
                    save_changes(user)
                if('-'+str(le_courrier.id)+'-' not in l_utilisateur.instanceCourrierArrivee):#on met le courrier dans les instances de celui qui retire
                    l_utilisateur.instanceCourrierArrivee+=str(le_courrier.id)+'-'  
        else:
            le_courrier=db.session.query(CourrierDepart).filter_by(id=idCourrier).first()
            if(params.get("idConcerne")):
                user=db.session.query(Utilisateur).filter_by(id=params.get("idConcerne")).first()
                user.instanceCourrierArrivee=user.instanceCourrierArrivee.replace('-'+str(le_courrier.id)+'-', '-')
                save_changes(user)
            else:
                users_depart=db.session.query(Utilisateur).from_statement(text("SELECT * FROM \
                generic_utilisateur WHERE instanceCourrierDepart LIKE '%-"+idCourrier+"-%'" )).all()
                for user in users_depart:
                    user.instanceCourrierDepart=user.instanceCourrierDepart.replace('-'+str(le_courrier.id)+'-', '-')
                    save_changes(user)
                if('-'+str(le_courrier.id)+'-' not in l_utilisateur.instanceCourrierDepart):#on met le courrier dans les instances de celui qui retire
                    l_utilisateur.instanceCourrierDepart+=str(le_courrier.id)+'-'
        """ le_courrier.lesConcernes="-"+str(l_utilisateur.id)+"-"
        le_courrier.utilisateur_id=l_utilisateur.id """
        

        separationCommentaire=le_courrier.trace.split("- ACTIONS SUR LE COURRIER -</div></center><br/><br/>")
        if(len(separationCommentaire)>1):
            le_courrier.trace=separationCommentaire[0]+"- ACTIONS SUR LE COURRIER -</div></center><br/><br/>"+\
           '<br/>- <b>Le '+datetime.now().strftime('%d/%m/%Y à %H:%M:%S')+'</b>'+ 'Retiré par <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/>' +separationCommentaire[1]
        else:
            le_courrier.trace+='<br/>- <b>Le '+datetime.now().strftime('%d/%m/%Y à %H:%M:%S')+'</b>'+\
        'Retiré par <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/>'

        save_changes(le_courrier)
        save_changes(l_utilisateur)
        total+=1


    return jsonify({"success":True,'message' : 'COURRIER(S) ['+params.get("idCourriers")+'] RETIRE(S) AVEC SUCCES', 'total' : total})

def  recuperer_courriers(params):
    #informations du front
    classe=params.get("classe")
    utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("idUtilisateur")).first()
    message=""
    total=0
    cloture=0
    for idc in params.get("idCourriers").split(','):
        le_courrier=None
        if(classe=="gec.CourrierArrivee"):
            le_courrier=db.session.query(CourrierArrivee).filter_by(id=idc).first()
            if(le_courrier.cloture):
                cloture+=1
                message += 'Courrier <b>N°'+idc+ '</b> Déjà clôturé.<br/>'
            else:
                if('-'+idc+'-' not in utilisateur.instanceCourrierArrivee):
                    utilisateur.instanceCourrierArrivee=utilisateur.instanceCourrierArrivee+idc+'-'
                    message += 'Courrier <b>N°'+idc+ '</b> récupéré avec succès.<br/>'
                    total+=1
        else:
            le_courrier=db.session.query(CourrierDepart).filter_by(id=idc).first()
            if(le_courrier.cloture):
                cloture+=1
                message += 'Courrier <b>N°'+idc+ '</b> Déjà clôturé.<br/>'
            else:
                if('-'+idc+'-' not in utilisateur.instanceCourrierDepart):
                    utilisateur.instanceCourrierDepart=utilisateur.instanceCourrierDepart+idc+'-'
                    message += 'Courrier <b>N°'+idc+ '</b> récupéré avec succès.<br/>'
                    total+=1

        #le_courrier.lesConcernes ="-"+str(utilisateur.id)+"-"
        le_courrier.utilisateur_id=utilisateur.id
        #le_courrier.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y à %H:%M:%S')+'</b> Récupéré par <font color="#256FBC">' + utilisateur.getNoms() + '</font>.<br/><br/>'
        db.session.merge(le_courrier)
        db.session.merge(utilisateur)
    
    try:
        db.session.commit()
        if(message!=""):
            response_object ={"success":True,'message' : 'COURRIER(S) RECUPERE(S) AVEC SUCCES : ['+str(total)+']<br/>COURRIER(S) DEJA CLOTURES(S) : ['+str(cloture)+']', 'total' : total}
        else:
            response_object ={"success":True,'message' : 'LE(S) COURRIER(S) SONT DEJA CHEZ VOUS !', 'total' : total}
        
    except Exception as e:
        response_object ={"success":False}

    return  response_object   

def  listerCourrierEnregistres(params):
    """  requete = "SELECT *, SUBSTRING(trace,locate('enregistré par', trace, 1)+37,locate('</font>..<br/><br/>', trace, 1)-locate('enregistré par', trace, 1)-45)  as enregistrePar FROM gec_courrier_"+params.get("typeCourrier")+\
         " WHERE (dateEnregistrement between '"+params.get("dateDebut")+ "' and '"+params.get("dateFin")+"') OR (dateEnregistrement between '"+params.get("dateFin")+"' and '"+params.get("dateDebut")+"')" """
    
    requete = "SELECT *, SUBSTRING(trace,locate('enregistré par', trace, 1)+37,locate('<br/>', trace, locate('enregistré par', trace))-locate('enregistré par', trace, 1)-45)  as enregistrePar FROM gec_courrier_"+params.get("typeCourrier")+\
         " WHERE STR_TO_DATE(dateEnregistrement, '%d/%m/%Y') between STR_TO_DATE('"+params.get("dateDebut")+ "', '%d/%m/%Y') and STR_TO_DATE('"+params.get("dateFin")+"', '%d/%m/%Y') "
    
    try:
        results=[dict(ligne) for ligne in db.session.execute(requete)]
    except Exception as e:
        return {"success":False}

    return jsonify({"success":True,"data":results})


def infosLotCourrier(params,ls):
   
    contenu=""
    nomTypeLot=""
    leLot=db.session.query(LotCourrier).filter_by(id=params.get("id")).first()
    if(leLot.typeLot == 'CA'):
        nomTypeLot= 'LOT DE COURRIERS ARRIVEE'
    else:
        nomTypeLot= 'LOT DE COURRIERS DEPART'
    contenu = nomTypeLot + ls
    contenu += 'LOT N° '+ str(leLot.id) + ls
    contenu += 'REF : ' + leLot.reference + ls + ls
    contenu += "LES COURRIERS DU LOT :" + ls
    contenu += "---------------------------------------" + ls  
    #récupération des courriers
    i=0
    total = 0
    for idc in leLot.lesCourriersIds.split(','):
        le_courrier=None
        if (idc!=''):
            i+=1
            if(leLot.typeLot == 'CA'):#récupération du courrier si arrivee ou départ
                le_courrier=db.session.query(CourrierArrivee).filter_by(id=idc).first()
            else:
                le_courrier=db.session.query(CourrierDepart).filter_by(id=idc).first() 
            if(le_courrier.nombrePages>1):
                contenu += str(i) + ". " + le_courrier.reference + ' (' + str(le_courrier.nombrePages) +  ' Pages' + ')' + ls
            else:
                contenu += str(i) + ". " + le_courrier.reference + ' (' + str(le_courrier.nombrePages) +  ' Page' + ')' + ls
            total += le_courrier.nombrePages
    contenu += "---------------------------------------" + ls + ls
    contenu += "TOTAL : " + str(total) + " Pages" + ls

    return contenu,leLot

def get_contenu_lot_ourrier(params):
    contenu=infosLotCourrier(params,'<br/>')[0]

    return {'contenu' : contenu}

def get_QrCode_lot_ourrier(params):
    qrValeur,le_lot=infosLotCourrier(params,'\n')
    UPLOAD_FOLDER = Parametre(code="P4").get_valeur()
    try:
        if not os.path.isdir(UPLOAD_FOLDER):#création du repertoire de chargement des fichiers s'il n'existe pas
            os.mkdir(UPLOAD_FOLDER,0o777)
        #creation du QR en png
        qrcodePNG = qrcode.make(qrValeur)
        qrcodePNG.save(UPLOAD_FOLDER+le_lot.reference+'.png')
        #Convertion en pdf 
        qrcodePDF = Image.open(UPLOAD_FOLDER+le_lot.reference+'.png')
        #ajout du code du conteneur à l'image
        qrcodePDF.convert('RGB').save(UPLOAD_FOLDER+le_lot.reference+'.pdf')
    except Exception as e:
        save_trace(params,f"Erreur génération QR code <b>{str(e)}</b>", "GENERATION QR CODE")

    return {'success': True}


def annuler_transfert_courrier(params):
    """ print("aaaaaaaaaaaaaaaaa")
    print(params) """
    #informations du front
    classe=params.get("classe")
    idCourrier=params.get("idCourrier")
    idUtilisateur=params.get("idUtilisateur")
    lastUserId=params.get("lastUserId")
    distinction=params.get("distinction")
    utilisateur=db.session.query(Utilisateur).filter_by(id=idUtilisateur).first()
    le_courrier=None
    instancesActuelles=""
    titre=""
    if(classe=="gec.CourrierArrivee"):
        utilisateur.instanceCourrierArrivee=utilisateur.instanceCourrierArrivee.replace('-'+idCourrier+'-', '-')
        le_courrier=db.session.query(CourrierArrivee).filter_by(id=idCourrier).first()
        """ titre = 'ANNULATION TRANSFERT COURRIER ARRIVEE'
        if(utilisateur.instanceCourrierArrivee == '-'):
            instancesActuelles=0
        else:
            instancesActuelles=len(utilisateur.instanceCourrierArrivee.split('-'))-2 """
    else:
        utilisateur.instanceCourrierDepart=utilisateur.instanceCourrierDepart.replace('-'+idCourrier+'-', '-')
        le_courrier=db.session.query(CourrierDepart).filter_by(id=idCourrier).first()
        """titre = 'ANNULATION TRANSFERT COURRIER DEPART'
         if(utilisateur.instanceCourrierDepart == '-'):
            instancesActuelles=0
        else:
            instancesActuelles=len(utilisateur.instanceCourrierDepart.split('-'))-2 """
    le_courrier.lesConcernes=le_courrier.lesConcernes.replace('-'+idUtilisateur+'-', '-')
    le_courrier.trace=le_courrier.trace.replace('<a href="#"><font color="red">[ Annuler ]</font><font color="white">:'+idUtilisateur+':'+lastUserId+':'+distinction+'</font></a>', '<font color="red">[ Annulé ! ]</font>')
    save_changes(utilisateur)
    save_changes(le_courrier)

    return jsonify({'success' : True, 'laTrace' : le_courrier.trace})  


def ajout_pieceJointes(params): #
    
    laDate=datetime.now()
    UPLOAD_FOLDER = Parametre(code="P18").get_valeur()+laDate.strftime('%Y%m%d')
    #recupération des information du front
    idUtilisateur=params.args.get("idUtilisateur")
    classe=params.args.get("classe")
    idCourrier=params.args.get("idCourrier")
    physique=params.form.get("physique")
    nature=params.form.get("nature")
    #creation du repertoir si il n'existe pas
    try:
        if not os.path.isdir(UPLOAD_FOLDER):#création du repertoire de chargement des fichiers s'il n'existe pas
            os.mkdir(UPLOAD_FOLDER,0o777)
    except Exception as e:
        save_trace(params.args,f"Erreur création dossier pièce jointe <b>{str(e)}</b>", "CREATION DOSSIER")
        return {"success":False,"totalFichiers":0,"totalImportes":0}  
    #recuperation des fichiers et copie vers le repertoire existant
    if 'fichiers[]' not in params.files: # on verifie si l'url contient des fichier et on les recupere
        return {"success":False,"totalFichiers":0,"totalImportes":0} 

    les_fichiers  = params.files.getlist('fichiers[]')
    cpt=0
    i=0
    for file in les_fichiers: # pour chaque fichier on crée un document, on udpload le fichier puis on enrégistre le document
        if(file):
            try:
                i+=1
                nomFichier = secure_filename(file.filename)
                laPiece=PieceJointe(dateAjout=datetime.now().strftime('%d/%m/%Y %H:%M:%S'),libelle=get_fichier_nom_ou_extension(nomFichier,0))
                laPiece.utilisateur_id=int(idUtilisateur)
                laPiece.url=datetime.now().strftime('%Y%m%d/%H%M%S')+'U'+idUtilisateur+"_"+str(i)+get_fichier_nom_ou_extension(nomFichier,1)
                laPiece.repertoire=laDate.strftime('%Y%m%d')
                laPiece.nature=nature
                laPiece.physique=physique
                if(physique=='true'):
                    laPiece.physique=1
                elif(physique=='false'):
                    laPiece.physique=0
                if(classe=="gec.CourrierArrivee"):
                    laPiece.courrierArrivee_id=int(idCourrier)
                else:
                    laPiece.courrierDepart_id=int(idCourrier)
                save_changes(laPiece)
                destination_fichier=os.path.join(UPLOAD_FOLDER,laPiece.url.split('/')[1])
                file.save(destination_fichier) #copie du fichier vers la destination
                cpt+=1
            except Exception as ex:
                save_trace(params.form,f"Erreur de copie de la pièce jointe <b>{file.filename}</b>", "COPIE PIECEJOINTE")

    return {"success":True,"totalFichiers":str(len(les_fichiers)),"totalImportes":str(cpt)}



def joindre_pieceComplementaire_Courrier(params):
    UPLOAD_FOLDER= Parametre(code="P16").get_valeur()
    dossier_temporaire= Parametre(code="P5").get_valeur()
    fichiers  = params.files.getlist('fichiers[]')
    classe=params.form.get("classe")
    idCourrier=params.form.get("idCourrier")
    codePiece=params.form.get("codePiece")
    le_courrier=None

    """ reference=params.form.get('referenceCourrier')
    urlCourrier =UPLOAD_FOLDER+params.form.get("urlCourrier")
     """  

    nomPiece = get_fichier_nom_ou_extension(secure_filename(fichiers[0].filename),0)
    #recupartion du courrier
    if(classe=="gec.CourrierArrivee"):
        le_courrier=db.session.query(CourrierArrivee).filter_by(id=idCourrier).first()
    else:
        le_courrier=db.session.query(CourrierDepart).filter_by(id=idCourrier).first()
    #création du repertoire de la pièce si ce repertoire n'existe pas
    try:
        if not os.path.isdir(UPLOAD_FOLDER+le_courrier.repertoire):#création du repertoire de chargement des fichiers s'il n'existe pas
            os.mkdir(UPLOAD_FOLDER+le_courrier.repertoire,0o777)
    except Exception as e:
        save_trace(params.form,f"Erreur création dossier Courrier <b>{str(e)}</b>", "CREATION DOSSIER")
        return {"success":False}

    url_tempo_PieceJointe = UPLOAD_FOLDER+le_courrier.url+codePiece+".pdf"
    url_PieceJointe=UPLOAD_FOLDER+le_courrier.url+"PJ.pdf"
    fichiers[0].save(url_tempo_PieceJointe)

    if (os.path.isfile(url_PieceJointe)):#si le fichier existe on l'ouvre sinon on ouvre le générique
        
        merger = PdfFileMerger(strict=False)
        open_file_tempo=open(url_PieceJointe, 'rb')
        merger.append(PdfFileReader(open_file_tempo))
        merger.append(PdfFileReader(open(url_tempo_PieceJointe, 'rb')))
        merger.write(url_PieceJointe)
        open_file_tempo.close()
        merger.close()
        #on supprime le fichier temporaire et on enregistre la trace
        #os.remove(url_tempo_PieceJointe)
    else:
        #copie du fichier vers la destination
        shutil.copyfile(url_tempo_PieceJointe, url_PieceJointe)
        #fichiers[0].save(UPLOAD_FOLDER+le_courrier.url+"PJ.pdf") #copie du fichier vers la destination


    return {'success': True}

def get_MesStats_Courriers(params):

    utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("idUtilisateur")).first()
    reponse={}
    reponse["success "]=True
    reponse["totalCourriersAnnotes"]=db.session.query(CourrierArrivee).filter(CourrierArrivee.etat=="ANNOTE").count()
    """ if(utilisateur):
        if(utilisateur.instanceCourrierDepart  == '-'):
            reponse["totalMesCourrierDeparts"]=0
            reponse["statMesCourrierDeparts"]=0
            reponse["statMesCourrierDepartsUrgent"]=0
            reponse["statMesCourrierDepartsTraite"]=0
            reponse["statMesCourrierDepartsNonLu"]=0
        else:
            reponse["totalMesCourrierDeparts"]=len(utilisateur.instanceCourrierDepart.split('-'))-2
            reponse["statMesCourrierDeparts"]=db.session.query(CourrierDepart).filter(CourrierDepart.lesConcernes.like('%-'+params.get("idUtilisateur")+'-%')).count()
            reponse["statMesCourrierDepartsUrgent"]=getTotalCourrierUrgent(utilisateur.instanceCourrierDepart,"depart")
            reponse["statMesCourrierDepartsTraite"],reponse["statMesCourrierDepartsNonLu"]=getTotalCourrierTraite(params.get("idUtilisateur"),reponse["totalMesCourrierDeparts"],"depart")
            
        
        if(utilisateur.instanceCourrierArrivee  == '-'):
            reponse["totalMesCourrierArrivees"]=0
            reponse["statMesCourrierArrivees"]=0
            reponse["statMesCourrierArriveesUrgent"]=0
            reponse["statMesCourrierArriveesTraite"]=0
            reponse["statMesCourrierArriveesNonLu"]=0
        else:
            reponse["totalMesCourrierArrivees"]=len(utilisateur.instanceCourrierArrivee.split('-'))-2
            reponse["statMesCourrierArrivees"]=db.session.query(CourrierArrivee).filter(CourrierArrivee.lesConcernes.like('%-'+params.get("idUtilisateur")+'-%')).count()
            reponse["statMesCourrierArriveesUrgent"]=getTotalCourrierUrgent(utilisateur.instanceCourrierArrivee,"arrivee")
            reponse["statMesCourrierArriveesTraite"],reponse["statMesCourrierArriveesNonLu"]=getTotalCourrierTraite(params.get("idUtilisateur"),reponse["totalMesCourrierArrivees"],"arrivee")
    """
    if(utilisateur):
        if(utilisateur.instanceCourrierDepart  == '-'):
            reponse["totalMesCourrierDeparts"]=0
        else:
            reponse["totalMesCourrierDeparts"]=len(utilisateur.instanceCourrierDepart.split('-'))-2
        reponse["statMesCourrierDeparts"]=db.session.query(CourrierDepart).filter(CourrierDepart.lesConcernes.like('%-'+params.get("idUtilisateur")+'-%')).count()
        reponse["statMesCourrierDepartsUrgent"]=getTotalCourrierUrgent(utilisateur.instanceCourrierDepart,"depart")
        reponse["statMesCourrierDepartsTraite"],reponse["statMesCourrierDepartsNonLu"]=getTotalCourrierTraite(params.get("idUtilisateur"),reponse["totalMesCourrierDeparts"],"depart")
            
        
        if(utilisateur.instanceCourrierArrivee  == '-'):
            reponse["totalMesCourrierArrivees"]=0
        else:
            reponse["totalMesCourrierArrivees"]=len(utilisateur.instanceCourrierArrivee.split('-'))-2
        reponse["statMesCourrierArrivees"]=db.session.query(CourrierArrivee).filter(CourrierArrivee.lesConcernes.like('%-'+params.get("idUtilisateur")+'-%')).count()
        reponse["statMesCourrierArriveesUrgent"]=getTotalCourrierUrgent(utilisateur.instanceCourrierArrivee,"arrivee")
        reponse["statMesCourrierArriveesTraite"],reponse["statMesCourrierArriveesNonLu"]=getTotalCourrierTraite(params.get("idUtilisateur"),reponse["totalMesCourrierArrivees"],"arrivee")


    return reponse
        
    

def getTotalCourrierTraite(utilisateur_id,totalInstance,classe):
    total=0
    totalNonLu=None
    TotalCourriers=0

    if classe=="arrivee":
        TotalCourriers=db.session.query(CourrierArrivee).filter(CourrierArrivee.lesConcernes.like('%-'+utilisateur_id+'-%')).count()
        totalNonLu=db.session.query(CourrierArrivee).filter(CourrierArrivee.lesConcernes.like('%-'+utilisateur_id+'-%'))\
            .filter(CourrierArrivee.ouvertPar.not_like('%-'+utilisateur_id+'-%')).count()
    else:
        TotalCourriers=db.session.query(CourrierDepart).filter(CourrierDepart.lesConcernes.like('%-'+utilisateur_id+'-%')).count()
        totalNonLu=db.session.query(CourrierDepart).filter(CourrierDepart.lesConcernes.like('%-'+utilisateur_id+'-%'))\
            .filter(CourrierDepart.ouvertPar.not_like('%-'+utilisateur_id+'-%')).count()

    
    total=TotalCourriers-totalInstance

    return total, totalNonLu

def getTotalCourrierUrgent(instance,classe):
    total=0
    for id_c in instance.split("-"):
        le_courrier=None
        if classe=="arrivee":
            le_courrier=db.session.query(CourrierArrivee).filter_by(id=id_c).first()
        else:
            le_courrier=db.session.query(CourrierDepart).filter_by(id=id_c).first()
            
        if le_courrier and le_courrier.priorite=="URGENT":
            total+=1
    return total

def get_courrier_nonLu(params):
    classe=params.get("classe")
    les_courrier=None
    if classe=="gec.CourrierArrivee":
        les_courrier=db.session.query(CourrierArrivee).filter(CourrierArrivee.lesConcernes.like('%-'+params.get("idUtilisateur")+'-%'))\
            .filter(CourrierArrivee.ouvertPar.not_like('%-'+params.get("idUtilisateur")+'-%'))
        CourrierSchema=GenericSchema(CourrierArrivee).add_schema().Schema(many=True)
    else:
        les_courrier=db.session.query(CourrierDepart).filter(CourrierDepart.lesConcernes.like('%-'+params.get("idUtilisateur")+'-%'))\
            .filter(CourrierDepart.ouvertPar.not_like('%-'+params.get("idUtilisateur")+'-%'))
        CourrierSchema=GenericSchema(CourrierDepart).add_schema().Schema(many=True)
          
    return jsonify({"success":True,"data":CourrierSchema.dump(les_courrier)})

def get_courrier_urgent(params):
    classe=params.get("classe")
    utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("idUtilisateur")).first()
    les_courrier=None
    if classe=="gec.CourrierArrivee":
        les_courrier=db.session.query(CourrierArrivee).filter(CourrierArrivee.id.in_(utilisateur.instanceCourrierArrivee.split('-')))\
            .filter(CourrierArrivee.priorite=="URGENT").all()
        CourrierSchema=GenericSchema(CourrierArrivee).add_schema().Schema(many=True)
    else:
        les_courrier=db.session.query(CourrierDepart).filter(CourrierDepart.id.in_(utilisateur.instanceCourrierDepart.split('-')))\
            .filter(CourrierDepart.priorite=="URGENT").all()
        CourrierSchema=GenericSchema(CourrierDepart).add_schema().Schema(many=True)

    return jsonify({"success":True,"data":CourrierSchema.dump(les_courrier)})

def get_Courrier_traite(params):
    classe=params.get("classe")
    utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("idUtilisateur")).first()
    les_courrier=None

    if classe=="gec.CourrierArrivee":
        les_courrier=db.session.query(CourrierArrivee).filter(CourrierArrivee.lesConcernes.like('%-'+params.get("idUtilisateur")+'-%'))\
            .filter(CourrierArrivee.id.notin_(utilisateur.instanceCourrierArrivee.split('-'))).all()
        CourrierSchema=GenericSchema(CourrierArrivee).add_schema().Schema(many=True)
    else:
        les_courrier=db.session.query(CourrierDepart).filter(CourrierDepart.lesConcernes.like('%-'+params.get("idUtilisateur")+'-%'))\
            .filter(CourrierDepart.id.notin_(utilisateur.instanceCourrierDepart.split('-'))).all()
        CourrierSchema=GenericSchema(CourrierDepart).add_schema().Schema(many=True)

    
    
    return jsonify({"success":True,"data":CourrierSchema.dump(les_courrier)})


def get_Total_Instance_Courriers(params):
    utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("idUtilisateur")).first()
    depart=0
    arrivee=0
    if(utilisateur):
        if(utilisateur.instanceCourrierDepart  == '-'):
            depart=0
        else:
            depart=len(utilisateur.instanceCourrierDepart.split('-'))-2
        if(utilisateur.instanceCourrierArrivee  == '-'):
            arrivee=0
        else:
            arrivee=len(utilisateur.instanceCourrierArrivee.split('-'))-2
        
    return str(depart+arrivee)

#Retourne les courriers pour lesquels, la date d'échéance reste 24h
def get_courrier_attente(params):
    utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("idUtilisateur")).first()
    depart=0
    arrivee=0
    le_text=""
    if utilisateur:
        if(utilisateur.instanceCourrierDepart  == '-'):
            depart=0
        else:
            le_text='SELECT  count(*) as depart FROM gec_courrier_depart WHERE id in ('+(utilisateur.instanceCourrierDepart.replace("-",",")[1:])[:-1]+')\
                AND DATEDIFF(NOW(), STR_TO_DATE( dateEcheance , "%d/%m/%Y" )) <=1'
            depart=db.session.execute(le_text).first()[0]

        if(utilisateur.instanceCourrierArrivee  == '-'):
            arrivee=0
        else:
            le_text='SELECT count(*) as arrivee FROM gec_courrier_arrivee WHERE id in ('+(utilisateur.instanceCourrierArrivee.replace("-",",")[1:])[:-1]+')\
                AND DATEDIFF(NOW(), STR_TO_DATE( dateEcheance , "%d/%m/%Y" )) <=1'
            arrivee=db.session.execute(le_text).first()[0]
    
    
    return str(depart+arrivee)

def get_mes_Instance_Courriers(params):
    utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("idUtilisateur")).first()
    if(utilisateur):
        return utilisateur.instanceCourrierDepart+ utilisateur.instanceCourrierArrivee[1:]
         
    return "-"

def getCasiersArmoire(params): # retoune les casiers dont l'id de l'armoire est passé en parametre
    id_armoire=params.get("id")
    casiers=db.session.query(Casier).from_statement(text("SELECT c.* FROM \
        gec_armoire a JOIN gec_palette p ON p.armoire_id=a.id \
        JOIN gec_casier c ON p.id=c.palette_id WHERE a.id=:idarmoire")).params(idarmoire=id_armoire).all()
    CasierSchema=GenericSchema(Casier).add_schema().Schema(many=True)
    return jsonify({"success":True,"data":CasierSchema.dump(casiers)})


def getContenu_cconteneur(params): # retoune les casiers dont l'id de l'armoire est passé en parametre
    
    requette="SELECT CONCAT('A','_',id) as id,reference,dateCourrier,objet,expediteur,'' as destinataire, trace,codeDroitConsultation, url FROM gec_courrier_arrivee  WHERE conteneur_id is null AND cconteneur_id="+params.get("id")
    requette+=" UNION SELECT CONCAT('D','_',id) as id,reference,dateCourrier,objet,'' as expediteur,destinataire, trace, codeDroitConsultation, url FROM gec_courrier_depart  WHERE conteneur_id is null AND cconteneur_id="+params.get("id")
    data=db.session.execute(requette)
    results=[dict(ligne) for ligne in data]

    return jsonify({"data":results,"total":len(results)})

# determine chez qui se trouve un courrier
def  getCourrierChezQui(params):
    #informations du front
    classe=params.get("classe")
    if(classe=="gec.CourrierArrivee"):
        resultat=db.session.query(Utilisateur).from_statement(text("SELECT * FROM \
        generic_utilisateur WHERE instanceCourrierArrivee LIKE '%-"+params.get("id")+"-%'" )).all()
    else:
        resultat=db.session.query(Utilisateur).from_statement(text("SELECT * FROM \
        generic_utilisateur WHERE instanceCourrierDepart LIKE '%-"+params.get("id")+"-%'" )).all()

    UtilisateurSchema=GenericSchema(Utilisateur).add_schema().Schema(many=True)
    return jsonify({"success":True,"data":UtilisateurSchema.dump(resultat)})

# determine tous ceux qui ont recu le courrier par transfert
def  getConcernesCourrier(params):
    classe=params.get("classe")
    le_courrier=None
    resultat=None
    if(classe=="gec.CourrierArrivee"):
        le_courrier=db.session.query(CourrierArrivee).filter_by(id=params.get("id")).first()
    else:
        le_courrier=db.session.query(CourrierDepart).filter_by(id=params.get("id")).first()

    if(le_courrier):
        resultat=db.session.query(Utilisateur).from_statement(text("SELECT * FROM \
        generic_utilisateur WHERE id in ("+(le_courrier.lesConcernes.replace("-",",")[1:])[:-1]+")" )).all()

        UtilisateurSchema=GenericSchema(Utilisateur).add_schema().Schema(many=True)
        return jsonify({"success":True,"data":UtilisateurSchema.dump(resultat)})
    
    return {"success":False}
#recupère un lot de courriesr scannés et le repartit au courriers contenu dans le lot selon leur nombre de page
def split_lot_file(params):
    #infos du front
    UPLOAD_FOLDER= Parametre(code="P16").get_valeur()
    dossier_deleted= Parametre(code="P19").get_valeur()
    fichiers  = params.files.getlist('fichiers[]')
    utilisateur=db.session.query(Utilisateur).filter_by(id=params.args.get("utilisateurId")).first()
    le_lot=db.session.query(LotCourrier).filter_by(id=params.args.get("idLot")).first()
    try:
        if not os.path.isdir(UPLOAD_FOLDER):#création du repertoire de chargement des fichiers s'il n'existe pas
            os.mkdir(UPLOAD_FOLDER,0o777)
    except Exception as e:
        save_trace(params.args,f"Erreur création dossier courrier <b>{str(e)}</b>", "CREATION DOSSIER")
         
    #enregistrement du fichier du lot, à supprimer après
    urlFichierLot=dossier_deleted+secure_filename(fichiers[0].filename)
    fichiers[0].save(urlFichierLot)
    #ouverture du fichier
    le_streamLot=open(urlFichierLot, "rb")
    inputpdf = PdfFileReader(le_streamLot)

    if(le_lot):
        cpt=0
        minRange=1
        maxRange=0
        les_urls=le_lot.urls.split('-')
        les_nombrePage=le_lot.lesNombrePages.split('-')
        totalPageAttendu=sum(list(map(int,les_nombrePage)))

        if(totalPageAttendu+1==inputpdf.numPages):
            for url in les_urls:
                nbrePage=int(les_nombrePage[cpt]) #recupération du nombre de page du fichier
                maxRange=minRange+ nbrePage
                output = PdfFileWriter()
                for page in range(inputpdf.numPages):
                    if(page >=minRange and page <maxRange):
                        output.addPage(inputpdf.getPage(page))
                with open(UPLOAD_FOLDER+url+".pdf", "wb") as outputStream:
                    output.write(outputStream)
                minRange=maxRange
                cpt+=1
        else:
            return {'success': False}
        le_streamLot.close()
        os.remove(urlFichierLot)
                
    
    return {'success': True}

#permet d'envoiyer un courrier avec ses pièce par mail
def send_courrier(params):
    """ print("eeeeeeeeeeeeeeeeeeee")
    print(params) """
    UPLOAD_FOLDER = Parametre(code="P18").get_valeur()
    COURRIER_URL = Parametre(code="P16").get_valeur()
    #infos du front
    emails=params.get("emails")
    objet=params.get("objet")
    #idsPiecesJointes=params.getlist("idsPiecesJointes")
    idsPiecesJointes=params.get("idsPiecesJointes")
    message=params.get("message")
    #recupération de l'utilisateur et du courrier
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("utilisateurId")).first()
    le_courrier=None
    if(params.get("typeCourrier")=="CourrierArrivee"):
        le_courrier=db.session.query(CourrierArrivee).filter_by(id=params.get("idCourrier")).first()
    else:
        le_courrier=db.session.query(CourrierDepart).filter_by(id=params.get("idCourrier")).first()
    
    
    separationCommentaire=le_courrier.trace.split("- ACTIONS SUR LE COURRIER -</div></center><br/><br/>")
    if(len(separationCommentaire)>1):
        le_courrier.trace=separationCommentaire[0]+"- ACTIONS SUR LE COURRIER -</div></center><br/><br/>"+\
        '<br/>- <b>Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b>'+\
        ', <font color="red"> Courrier</font></b> envoyer par mail par <font color="#256FBC">'+l_utilisateur.getNoms()+\
        ' aux destinataires :'+emails+'</font><br/>' +separationCommentaire[1]
    else:
        le_courrier.trace+='<br/>- <b>Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b>'+\
        ', <font color="red"> Courrier</font></b> envoyer par mail par <font color="#256FBC">'+l_utilisateur.getNoms()+\
        ' aux destinataires :'+emails+'</font><br/>'
    #si on arrivee à envoyer le mail, on enregistre la trace
    COURRIER_URL+=le_courrier.url+".pdf"
    if(l_utilisateur.Send_Mail_Courrier(UPLOAD_FOLDER,emails,objet,idsPiecesJointes,message,COURRIER_URL)):
        save_changes(le_courrier)
    else:
        return {'success': False} 

    return {'success': True} 

""" def send_courrier(params):
    credentials = ('50226557-ddc5-4eba-a561-45d95e58a160', '56fbc954-f0b3-4aa4-ac67-980ca68e72d5')

    account = Account(credentials)
    if account.authenticate(scopes=['basic', 'message_all']):
        print('aaaaaaaaaaaaaaaaaaaaaa!')
        print('Authenticated!')
    m = account.new_message()
    m.to.add('nyandakoffi@gmail.com')
    m.subject = 'Testing!'
    m.body = "George Best quote: I've stopped drinking, but only while I'm asleep."
    m.send()

    return {'success': True} """

def extraire_courrier(params):
    dossier = Parametre(code="P16").get_valeur()
    dossier_temporaire=Parametre(code="P17").get_valeur()
    num_page_a_extraire=int(params.get('numPageOcr'))
    typeCourrier=params.get('typeCourrier')
    le_courrier=None
    response_object = {'success': False} 
    if(typeCourrier=="OCR_CourrierArrivee"):
        le_courrier=db.session.query(CourrierArrivee).filter_by(id=params.get("id")).first()
    else:
        le_courrier=db.session.query(CourrierDepart).filter_by(id=params.get("id")).first()

    if(le_courrier):
        chemin_fichier=dossier+le_courrier.url+".pdf"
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

def courrier_confidentiel(params):
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("idUtilisateur")).first()
    la_classe=params.get("classe")
    la_table=""
    if(la_classe=="gec.CourrierArrivee"):
        la_table="gec_courrier_arrivee"
    else:
        la_table="gec_courrier_depart"
    
    requette="SELECT * FROM "+la_table+"  WHERE ouvrablePar= upper(MD5(concat('"+l_utilisateur.civilite+"','"+l_utilisateur.nom+"','"+l_utilisateur.prenoms+"',reference)))  ORDER BY id DESC"
    """ print("zzzzzzzzzzzzzzzzzzzzzzz")
    print(requette) """
    requetteTotal = requette.replace("*","count(*) as total")
    db.session.expire_all()
    db.session.remove()
    results=[dict(ligne) for ligne in db.session.execute(requette)]

    return jsonify({"data":results,"total":db.session.execute(requetteTotal).first()[0]})

def  deleguer_ourriers(params):
    #informations du front
    """ print("aaaaaaaaaaaaaaaaaaaa")
    print(params) """
    classe=params.get("classe")
    utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("idCollaborateur")).first()
    for idc in params.get("ids").split(','):#pour chaque courrier on attribue ouvrable par au collaborateur désigne
        le_courrier=None
        if(classe=="gec.CourrierArrivee"):
            le_courrier=db.session.query(CourrierArrivee).filter_by(id=idc).first()
        else:
            le_courrier=db.session.query(CourrierDepart).filter_by(id=idc).first()
            
        if(le_courrier):
            le_courrier.ouvrablePar=hashlib.md5((utilisateur.civilite+utilisateur.nom+utilisateur.prenoms+le_courrier.reference).encode()).hexdigest().upper()
            #ajout de l'utilisateur aux concernés
            if('-'+str(utilisateur.id)+'-' not in le_courrier.lesConcernes):
                le_courrier.lesConcernes+=str(utilisateur.id)+'-'

            db.session.merge(le_courrier)

    
    try:
        db.session.commit()
    except Exception as e:
        return {"success":False}

    return jsonify({"success":True})


def QRCodeCourrier(params):
    classe=params.get("classe")
    les_courrier=None
    if(classe=="gec.CourrierArrivee"):
        les_courrier=db.session.query(CourrierArrivee).filter(CourrierArrivee.id.in_(params.get("ids").split(','))).all()
    else:
        les_courrier=db.session.query(CourrierDepart).filter(CourrierDepart.id.in_(params.get("ids").split(','))).all()
        
    if(les_courrier):
        docWord = Doc()
        qrValeur=""
        for courrier in les_courrier:
            qrValeur= courrier.url+":"+str(courrier.id)+":"+classe.split('.')[1]
           
            p = docWord.add_paragraph()
            p.add_run("Réf: "+courrier.reference).bold = True
            #creation du QR en png
            qrcodePNG = qrcode.make(qrValeur)
            bufferQrcode = io.BytesIO()
            #enregistrement en binaire
            qrcodePNG.save(bufferQrcode)
            bufferQrcode.seek(0)
            docWord.add_picture(bufferQrcode, width=Inches(4))
            docWord.add_page_break() 
        
        buffer = io.BytesIO()
        docWord.save(buffer)
        buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        attachment_filename='qrcode de courrier.docx'
    )

def importer_courrierParQrcode(params):       
    fichier  = params.files.get('fichiers[]')
    UPLOAD_FOLDER= Parametre(code="P16").get_valeur()

    if(fichier):
        
        pdf_reader = PdfFileReader(fichier)
        cpt=1
        listUrlNumPage=[]
        for page in pdf_reader.pages: #on recherche les page contenant les qrcode et on constitue une liste d'url et de numero de page

            # Create output PDF writer and add first page
            pdf_writer=PdfFileWriter()
            pdf_writer.add_page(page)

            # Write output PDF data to memory buffer
            buffer = io.BytesIO()
            pdf_writer.write(buffer)
            buffer.seek(0)

            # Convert output PDF data to image and save as PNG file
            #images = convert_from_bytes(buffer.getvalue(), fmt='png',poppler_path=r"C:\Program Files (x86)\poppler-24.02.0\Library\bin")
            images = convert_from_bytes(buffer.getvalue(), fmt='png')
  
            try:
                for image in images:
                    decoded = pyzbar.decode(image)
                    if decoded and decoded[0].type=="QRCODE": #si on trouve un qrcode on est au prochain courrier
                        urlIdClasse=decoded[0].data.decode().split(":")
                        listUrlNumPage.append({"url":urlIdClasse[0],"id":urlIdClasse[1],"classe":urlIdClasse[2],"page":cpt})
            except Exception as e:
                print("eeeeeeeeeeeeeee")       
            cpt+=1 

        buffer. close()
        #on parcour la liste et on insert les fichier des courrier en fontion de l'url et de la plage de page
        minRange=1
        maxRange=1
        i=0
        totalCourrier=len(listUrlNumPage)

        for  urlNumPage in listUrlNumPage:
            le_courrier=None
            #recupération du courrier
            if urlNumPage['classe']=="CourrierArrivee":
                le_courrier=db.session.query(CourrierArrivee).filter_by(id=urlNumPage['id']).first()
            else:
                le_courrier=db.session.query(CourrierDepart).filter_by(id=urlNumPage['id']).first()
            
            if(le_courrier): 
                try:
                    if not os.path.isdir(UPLOAD_FOLDER+urlNumPage['url'].split("/")[0]):#création du repertoire de chargement des fichiers s'il n'existe pas
                        os.mkdir(UPLOAD_FOLDER+urlNumPage['url'].split("/")[0],0o777)
                except Exception as e:
                    save_trace(params.form,f"Erreur création dossier Courrier <b>{str(e)}</b>", "CREATION DOSSIER")
                    return {"success":False}  
                
                if(i+1<totalCourrier):

                    maxRange=listUrlNumPage[i+1]['page']
                    output = PdfFileWriter()
                    for page in range(minRange,maxRange-1):
                        output.addPage(pdf_reader.getPage(page))
                    
                    with open(UPLOAD_FOLDER+urlNumPage['url']+".pdf", "wb") as outputStream:
                        output.write(outputStream)
                    minRange=maxRange
                
                if(i+1==totalCourrier):#le dernier courrier
                    output = PdfFileWriter()
                    for page in range(listUrlNumPage[i]['page'],pdf_reader.numPages):
                        output.addPage(pdf_reader.getPage(page))

                    with open(UPLOAD_FOLDER+urlNumPage['url']+".pdf", "wb") as outputStream:
                        output.write(outputStream) 
                le_courrier.numerise=1
                db.session.add(le_courrier)
            i+=1
            
        db.session.commit()               

    return {'success': True}





def set_instance_attribut(params,instance,new): #permet d'ajouter les valeur des attributs à une instance à partir des valeurs url
    for p in params:
        if(new and p=="id"): # si nouveau ne pas récuperer l'id de l'instance
            pass
        else:
            valeur=params.get(p)
            if(params.get(p)=='true'):
                valeur=1
            elif(params.get(p)=='false'):
                valeur=0
            elif(params.get(p)==''):
                valeur=None  
            setattr(instance,p,valeur)
            
    return instance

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

def get_fichier_nom_ou_extension(filename,type):#type=0 ou 1, si 0 nom sinon extension
    return os.path.splitext(filename)[type]


