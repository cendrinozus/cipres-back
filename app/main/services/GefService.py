#GedService regroupe tous les services génériques du package Ged qui sont utilisés dans l'application. Ces services retounent des json qui sont exploités par le front
#Les services GEF font référence à tout traitement en dehors des CRUD de GenericService.py, qui sont fait sur les meubles, etagères, compartiments, conteneurs,documents
from datetime import datetime
#import pywhatkit as kit
from xmlrpc.client import DateTime
from app.main import  db
from app.main.models.ged.conteneur import Conteneur
from flask import jsonify, make_response, redirect,request, send_from_directory,send_file
from sqlalchemy import text, true
import os,io
import base64
import shutil
import pdfplumber
import   copy, collections
import openpyxl
import warnings
import pandas as pd
from num2words import num2words
from PyPDF2 import PdfFileReader,PdfFileWriter,PdfFileMerger 
from PIL import Image, ImageFont, ImageDraw
from io import BytesIO
from sqlalchemy import func
from docx import Document as Doc
from docx.shared import Pt,Inches
from email.header import decode_header
from werkzeug.utils import secure_filename
from app.main.models.GenericSchema import GenericSchema
from app.main.models.generic.entite import Entite
from app.main.models.generic.fonction import Fonction
from app.main.models.generic.parametre import Parametre
from app.main.models.generic.trace import Trace
from app.main.models.generic.etat import Etat
from app.main.models.generic.utilisateur import Utilisateur
from app.main.models.generic.groupe import Groupe
from app.main.models.gec.courrier_arrivee import CourrierArrivee

from app.main.models.gef.balance import Balance
from app.main.models.gef.compte import Compte
from app.main.models.gef.etat_financier import EtatFinancier
from app.main.models.gef.rubrique import Rubrique
from app.main.models.gef.sous_rubrique import SousRubrique
from app.main.models.gef.poste import Poste




#enregistrement d'état financier
def save_etatFinancier(params):
    etat=EtatFinancier()
    etat.annee=params.get("annee")
    etat.libelle=params.get("libelle")
    etat.reportANouveau=0
    #récupération de l'ancien etat financier
    ancienEtat=db.session.query(EtatFinancier).filter_by(annee=int(etat.annee)-1).first()
    if(ancienEtat):
        etat.reportANouveau=ancienEtat.reportANouveau+ancienEtat.resultat

    db.session.add(etat)
    db.session.commit()

    
    return {"success":True}

#importation des fiches de suivi budgetaire et du budget
""" def importer_balance (params):
    

    etatFinancier=db.session.query(EtatFinancier).filter_by(id=params.form.get("etatFinancier_id")).first()
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.form.get("utilisateurId")).first()
    if 'fichiers[]' not in params.files: # on verifie si l'url contient des fichier et on les recupere
        return {"success":False}  
    # 
    if(etatFinancier):
        #Suppression ancienne banlance de cet état financier
        etatFinancier.EffacerAncienneBalance()
        
        fichiers  = params.files.getlist('fichiers[]')
        etatFinancier.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red">  '+\
            ' </font> <font color="#256FBC">Importation de la balance des comptes </font> par <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'

        nomsColonne=['COMPTE','LIBELLE','MOUVEMENT DEBIT','MOUVEMENT CREDIT','SOLDE DEBIT','SOLDE DEBIT']
        for file in fichiers: # pour chaque fichier on recupere le contenu, si la première ligne commence par NOM
            if file:
                df = pd.read_excel(io=file,header=None,names=nomsColonne)
                #remplacer NA par ''
                df.fillna('', inplace=True)
                totalProduit=0
                totalExploitation=0
                totalPretAuxPersonnel=0
                listeCompteInexistant="Les comptes suivants n'existent pas dans la base !\n\r Veuillez d'abord les créer.\n\r"
                totalCompteInexistant=0
                listeSousRubriqueInexistant="Les comptes suivants ne possède pas de sous-rubriques !\n\r Veuillez les paramétrer.\n\r"
                totalSousRubriqueInexistant=0
                for row in df.itertuples():
                    codeCompteExel=str(row[1]).replace(".0","")
                    if(codeCompteExel!=""): #si le code du compte existe on recherche le compte en question
                       
                        comptes=db.session.query(Compte).filter_by(code=codeCompteExel).all()
                        if(len(comptes)!=0):
                            for compte in comptes:
                                balance=Balance(id=None)
                                balance.etatFinancier_id=etatFinancier.id
                                balance.compte_id=compte.id
                                balance.code=codeCompteExel
                                balance.debit=0
                                if(row[5]!=""):
                                    balance.debit=float(str(row[5]))
                                balance.credit=0
                                if(row[6]!=""):
                                    balance.credit=float(str(row[6]))

                                if(not(balance.credit==0 and balance.debit==0)):
                                    #SUBVENTIONS D’INVESTISSEMENT ET D’EQUIPEMENT INSCRITES AU COMPTE DE RESULTAT
                                    if(compte.code=="149100"):
                                        if(balance.credit!=0):
                                            balance.credit=-balance.credit
                                        if(balance.debit!=0):
                                            balance.debit=-balance.debit

                                    if(compte.sousrubrique):
                                        #type de d'etat pour la balance
                                        balance.typeRubrique=compte.sousrubrique.rubrique.typeRubrique
                                        #regles de gestions des sous rubriques
                                        if(compte.sousrubrique.code=="PTE" and balance.debit!=0):
                                            balance.debit=-balance.debit
                                        if(compte.sousrubrique.code in ["MFI","DAP"] and balance.credit!=0):
                                            balance.credit=-balance.credit
                                       
                                        if(compte.sousrubrique.code=="DEX" and  balance.debit!=0):
                                            balance.typeRubrique="Actif"
                                        #compte FOURNISSEUR
                                        if(compte.code=="401400"):
                                            if(compte.sousrubrique.code=="DEX" and  balance.debit!=0):
                                                balance.typeRubrique="Passif"
                                                balance.debit=0
                                            elif(compte.sousrubrique.code=="CRX" and  balance.credit!=0):
                                                balance.credit=0
                                        #Calcul des produits et des charges d'exploitation
                                        if(compte.sousrubrique.rubrique.code=="PE"):
                                            totalProduit+=(balance.credit+balance.debit)
                                        elif (compte.sousrubrique.rubrique.code=="CE"):
                                            totalExploitation+=(balance.credit+balance.debit)
                                        #calcul prêt personnel
                                        if(compte.code.startswith("256")):
                                            totalPretAuxPersonnel+=(balance.credit+balance.debit)
                                        
                                        
                                        db.session.add(balance)

                                    else:
                                        listeSousRubriqueInexistant+=codeCompteExel+ ", "
                                        totalSousRubriqueInexistant+=1
                                    
                        else:
                            listeCompteInexistant+=codeCompteExel+ ", "
                            totalCompteInexistant+=1
                
               
    
                if(totalCompteInexistant==0):
                    if(totalSousRubriqueInexistant==0):
                        etatFinancier.resultat= totalProduit- totalExploitation
                        #Balance resultat
                        lecode="122039"
                        if(etatFinancier.resultat<0):
                            lecode="139100"
                        balanceResultat=set_infos_balance(lecode,etatFinancier.resultat,etatFinancier.id)
                        #balance report à nouveau
                        lecode="121100"
                        if(etatFinancier.reportANouveau<0):
                            lecode="129100" 
                        balanceReportANouveau=set_infos_balance(lecode,etatFinancier.reportANouveau,etatFinancier.id)
                        #balance prêt au personne
                        balancePretPersonnel=set_infos_balance("256100",totalPretAuxPersonnel,etatFinancier.id)
                        #balance subvention d'equipement compte 141100
                        balance149100=db.session.query(Balance).filter_by(code="149100",etatFinancier_id=etatFinancier.id).first()
                        balance141100=db.session.query(Balance).filter_by(code="141100",etatFinancier_id=etatFinancier.id).first()
                        if(balance141100):
                            if(balance149100 and balance141100):
                                balance141100=set_infos_balance("141100",balance149100.credit+balance149100.debit+balance141100.credit+balance141100.debit,etatFinancier.id)
                            db.session.add(balance141100)
                        
                        db.session.add(balancePretPersonnel)
                        db.session.add(balanceResultat)
                        db.session.add(balanceReportANouveau)
                        db.session.add(etatFinancier) 
                       
                        try:
                            db.session.commit()
                        except Exception as e:
                            db.session.rollback()
                            return {"success":False}
                    else:
                        return {"success":False,"message":listeSousRubriqueInexistant}
                else:
                    return {"success":False,"message":listeCompteInexistant}   

    return {"success":True}
 """

def importer_balance (params):
    

    etatFinancier=db.session.query(EtatFinancier).filter_by(id=params.form.get("etatFinancier_id")).first()
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.form.get("utilisateurId")).first()
    if 'fichiers[]' not in params.files: # on verifie si l'url contient des fichier et on les recupere
        return {"success":False}  
    # 
    if(etatFinancier):
        #Suppression ancienne banlance de cet état financier
        etatFinancier.EffacerAncienneBalance()
        
        fichiers  = params.files.getlist('fichiers[]')
        etatFinancier.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red">  '+\
            ' </font> <font color="#256FBC">Importation de la balance des comptes </font> par <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'

        nomsColonne=['COMPTE','LIBELLE','MOUVEMENT DEBIT','MOUVEMENT CREDIT','SOLDE DEBIT','SOLDE DEBIT']
        for file in fichiers: # pour chaque fichier on recupere le contenu, si la première ligne commence par NOM
            if file:
                df=pd.read_excel(io=file,header=None,skiprows=12,usecols=[0,3,9,12,14,17],names=nomsColonne)
                #remplacer NA par ''
                df.fillna('', inplace=True)
                totalProduit=0
                totalExploitation=0
                totalPretAuxPersonnel=0
                listeCompteInexistant="Les comptes suivants n'existent pas dans la base !\n\r Veuillez d'abord les créer.\n\r"
                totalCompteInexistant=0
                listeSousRubriqueInexistant="Les comptes suivants ne possède pas de sous-rubriques !\n\r Veuillez les paramétrer.\n\r"
                totalSousRubriqueInexistant=0
                for row in df.itertuples():
                    codeCompteExel=str(row[1]).replace(".0","")
                    if(codeCompteExel!=""): #si le code du compte existe on recherche le compte en question
                       
                        comptes=db.session.query(Compte).filter_by(code=codeCompteExel).all()
                        if(len(comptes)!=0):
                            for compte in comptes:
                                balance=Balance(id=None)
                                balance.etatFinancier_id=etatFinancier.id
                                balance.compte_id=compte.id
                                balance.code=codeCompteExel
                                balance.debit=0
                                if(row[5]!=""):
                                    balance.debit=float(str(row[5]))
                                balance.credit=0
                                if(row[6]!=""):
                                    balance.credit=float(str(row[6]))

                                if(not(balance.credit==0 and balance.debit==0)):
                                    #SUBVENTIONS D’INVESTISSEMENT ET D’EQUIPEMENT INSCRITES AU COMPTE DE RESULTAT
                                    if(compte.code=="149100"):
                                        if(balance.credit!=0):
                                            balance.credit=-balance.credit
                                        if(balance.debit!=0):
                                            balance.debit=-balance.debit

                                    if(compte.sousrubrique):
                                        #type de d'etat pour la balance
                                        balance.typeRubrique=compte.sousrubrique.rubrique.typeRubrique
                                        #regles de gestions des sous rubriques
                                        if(compte.sousrubrique.code in ["PTE","RPA"] and balance.debit!=0):
                                            balance.debit=-balance.debit
                                        if(compte.sousrubrique.code in ["MFI","DAP"] and balance.credit!=0):
                                            balance.credit=-balance.credit
                                        
                                       
                                        if(compte.sousrubrique.code=="DEX" and  balance.debit!=0):
                                            balance.typeRubrique="Actif"
                                        #compte FOURNISSEUR
                                        if(compte.code=="401400"):
                                            if(compte.sousrubrique.code=="DEX" and  balance.debit!=0):
                                                balance.typeRubrique="Passif"
                                                balance.debit=0
                                            elif(compte.sousrubrique.code=="CRX" and  balance.credit!=0):
                                                balance.credit=0
                                        #Calcul des produits et des charges d'exploitation
                                        if(compte.sousrubrique.rubrique.code=="PE"):
                                            totalProduit+=(balance.credit+balance.debit)
                                        elif (compte.sousrubrique.rubrique.code=="CE"):
                                            totalExploitation+=(balance.credit+balance.debit)
                                        #calcul prêt personnel
                                        if(compte.code.startswith("256")):
                                            totalPretAuxPersonnel+=(balance.credit+balance.debit)
                                        
                                        
                                        db.session.add(balance)

                                    else:
                                        listeSousRubriqueInexistant+=codeCompteExel+ ", "
                                        totalSousRubriqueInexistant+=1
                                    
                        else:
                            listeCompteInexistant+=codeCompteExel+ ", "
                            totalCompteInexistant+=1
                
               
    
                if(totalCompteInexistant==0):
                    if(totalSousRubriqueInexistant==0):
                        etatFinancier.resultat= totalProduit- totalExploitation
                        #Balance resultat
                        lecode="122039"
                        if(etatFinancier.resultat<0):
                            lecode="139000"
                        balanceResultat=set_infos_balance(lecode,etatFinancier.resultat,etatFinancier.id)
                        #balance report à nouveau
                        lecode="121100"
                        if(etatFinancier.reportANouveau<0):
                            lecode="129100" 
                        balanceReportANouveau=set_infos_balance(lecode,etatFinancier.reportANouveau,etatFinancier.id)
                        #balance prêt au personne
                        balancePretPersonnel=set_infos_balance("256100",totalPretAuxPersonnel,etatFinancier.id)
                        #balance subvention d'equipement compte 141100
                        balance149100=db.session.query(Balance).filter_by(code="149100",etatFinancier_id=etatFinancier.id).first()
                        balance141100=db.session.query(Balance).filter_by(code="141100",etatFinancier_id=etatFinancier.id).first()
                        if(balance141100):
                            if(balance149100 and balance141100):
                                balance141100=set_infos_balance("141100",balance149100.credit+balance149100.debit+balance141100.credit+balance141100.debit,etatFinancier.id)
                            db.session.add(balance141100)
                        
                        db.session.add(balancePretPersonnel)
                        db.session.add(balanceResultat)
                        db.session.add(balanceReportANouveau)
                        db.session.add(etatFinancier) 
                       
                        try:
                            db.session.commit()
                        except Exception as e:
                            db.session.rollback()
                            return {"success":False}
                    else:
                        return {"success":False,"message":listeSousRubriqueInexistant}
                else:
                    return {"success":False,"message":listeCompteInexistant}   

    return {"success":True}


def set_infos_balance(lecode,lecredit,l_etatFinancier_id): 
    balance=None
    balance=db.session.query(Balance).filter_by(code=lecode,etatFinancier_id=l_etatFinancier_id).first()
    if(balance):
        balance.credit=lecredit
    else:
        balance=Balance(id=None,code=lecode,credit=lecredit,etatFinancier_id=l_etatFinancier_id)
        compte=db.session.query(Compte).filter_by(code=balance.code).first()
        if(compte):
            balance.compte_id=compte.id
            if compte.sousrubrique:
                balance.typeRubrique=compte.sousrubrique.rubrique.typeRubrique
            else:
                print("eeeeeeeeeeeeeeeeeeeeeeeee")
                print(f"Compte compte {compte.code} n'a pas de rubrique ou sous rubrique")

            
    return balance



def importer_etat (params):
    laDate=datetime.now()
    UPLOAD_FOLDER = Parametre(code="P30").get_valeur()+laDate.strftime('%Y%m%d')
    utilisateur_id=params.form.get("etatFinancier_id")
    #recupération des information du front
    etatFinancier=db.session.query(EtatFinancier).filter_by(id=utilisateur_id).first()    
    if 'fichiers[]' not in params.files: # on verifie si l'url contient des fichier et on les recupere
        return {"success":False}  
    # 
    if(etatFinancier):
        fichiers  = params.files.getlist('fichiers[]')
        try:
            if not os.path.isdir(UPLOAD_FOLDER):#création du repertoire de chargement des fichiers s'il n'existe pas
                os.mkdir(UPLOAD_FOLDER,0o777)
        except Exception as e:
            save_trace(utilisateur_id,f"Erreur création dossier sauvegarde <b>{str(e)}</b>", "CREATION DOSSIER")
            return {"success":False}
    
        for file in fichiers: # pour chaque fichier on crée un document, on udpload le fichier puis on enrégistre le document
            if file:
                try:
                    nomFichier = secure_filename(file.filename)
                    etatFinancier.url=datetime.now().strftime('%Y%m%d/%H%M%S')+'U'+utilisateur_id+get_fichier_nom_ou_extension(nomFichier,1)
                    
                    destination_fichier=os.path.join(UPLOAD_FOLDER, etatFinancier.url.split('/')[1])
                    file.save(destination_fichier) #copie du fichier vers la destination
                    
                    save_changes(etatFinancier)
                    
                except Exception as e:
                    save_trace(utilisateur_id,f"Erreur enregistrement document <b>{str(e)}</b>", "ENREGISTREMENT DOCUMENT")
                    return {"success":False}
    

    return {"success":True}

# affectation des rubrique aux comptes
def affecter_sousRubriques_comptes(params):
    sousRubrique_id=params.get("sousRubrique_id")
    ids=params.get("ids")
    for l_id in ids.split(','):
        compte=db.session.query(Compte).filter_by(id=l_id).first()
        compte.sousRubrique_id=sousRubrique_id
        db.session.add(compte)
    save_changes_rollBack(db)

    return {"success":True}

# affectation des rubrique aux comptes
def affecter_sousRubriques_comptes(params):
    sousRubrique_id=params.get("sousRubrique_id")
    ids=params.get("ids")
    for l_id in ids.split(','):
        poste=db.session.query(Poste).filter_by(id=l_id).first()
        poste.sousRubrique_id=sousRubrique_id
        db.session.add(poste)
    save_changes_rollBack(db)

    return {"success":True}

def modifier_balance (params):
    
    balance=db.session.query(Balance).filter_by(id=params.get("id")).first()
    if(balance):
        balance.credit=params.get("credit")
        balance.debit=params.get("debit")
        save_changes(balance)
        lecode='122039'
        if (balance.etatfinancier.resultat<0): 
            lecode='139100'
            
        balanceResultat=db.session.query(Balance).filter_by(code=lecode).first()
        if(balanceResultat):
            balanceResultat.credit=balance.etatfinancier.resultat
            db.session.merge(balanceResultat)
            save_changes_rollBack(db) 

    return {"success":True}

#importation des sous compte et compte
def importer_compte (params):
    if 'fichiers[]' not in params.files: # on verifie si l'url contient des fichier et on les recupere
        return {"success":False}
    fichiers  = params.files.getlist('fichiers[]')
    for file in fichiers: # pour chaque fichier on recupere le contenu, si la première ligne commence par NOM
        if file:
            df = pd.read_excel(file)
            #remplacer NA par ''
            df.fillna('', inplace=True)             
            #COMPTE
            for i in range(len(df)):
                if(df.loc[i, "CODE"]): 
                    #recuperation du sous chapitre
                    le_code=str(df.loc[i, "CODE"])
                    #on verifie si le compte existe
                    le_compte=db.session.query(Compte).filter_by(code=le_code).first()
                    if(not le_compte):
                        compte=Compte()
                        compte.code=le_code
                        compte.libelle=str(df.loc[i, "LIBELLE"])
                        nature=str(df.loc[i, "NATURE"])
                        if(nature=="Amortis./Provision"):
                            compte.estAmortProvision=1
                        db.session.add(compte)                                          
            db.session.commit()
                
    return {"success":True}

def update_compte (params):
    if 'fichiers[]' not in params.files: # on verifie si l'url contient des fichier et on les recupere
        return {"success":False}
    fichiers  = params.files.getlist('fichiers[]')
    for file in fichiers: # pour chaque fichier on recupere le contenu, si la première ligne commence par NOM
        if file:
            df = pd.read_excel(file)
            #remplacer NA par ''
            df.fillna('', inplace=True)             
            #COMPTE
            for i in range(len(df)):
                if(df.loc[i, "CODE"]): 
                    #recuperation du sous chapitre
                    le_code=str(df.loc[i, "CODE"])
                    #on verifie si le compte existe
                    le_compte=db.session.query(Compte).filter_by(code=le_code).first()
                    if(le_compte):
                        le_compte.libelle=str(df.loc[i, "LIBELLE"])
                       
                        db.session.add(le_compte)                                          
            db.session.commit()
                
    return {"success":True}

#importation des prevision par fichier excel
def importer_poste (params):
     
    if 'fichiers[]' not in params.files: # on verifie si l'url contient des fichier et on les recupere
        return {"success":False}
    fichiers  = params.files.getlist('fichiers[]')
    for file in fichiers: # pour chaque fichier on recupere le contenu, si la première ligne commence par NOM
        if file:
            warnings.filterwarnings('ignore')
            wrkbk = openpyxl.load_workbook(file)  
            sh = wrkbk.active     
            if(sh.cell(1, 1).value and sh.cell(1, 3).value and sh.cell(1, 1).value.strip()=='TYPE' and sh.cell(1, 3).value.strip()=='LIBELLE'): 
                df = pd.read_excel(file)
                #remplacer NA par ''
                df.fillna('', inplace=True) 
                for i in range(len(df)):
                    if(df.loc[i, "TYPE"]): #s'il existe un TYPE sur la ligne
                        
    
                        if(df.loc[i, "CODE"]!=""):
                            le_code=str(df.loc[i, "CODE"])
                            le_type=str(df.loc[i, "TYPE"])
                            if(le_type=="SRUBRIQUE"):
                                # on vérifie le sous chapitre
                                le_Srubrique=db.session.query(SousRubrique).filter_by(code=le_code).first()
                                if(le_Srubrique):
                                    y=1
                                    print("ffffffffffffffffffffffff")
                                   
                                    
                                    while(i+y<len(df) and str(df.loc[i+y, "TYPE"])=="Détails"  ):
                                        #on verifie si le POSTE existe 
                                        le_codePoste=str(df.loc[i+y, "CODE"])
                                        le_poste=db.session.query(Poste).filter_by(code=le_codePoste,sousRubrique_id=le_Srubrique.id).first()
                                        if(not le_poste ):
                                            poste=Poste()
                                            poste.code=le_codePoste
                                            poste.libelle=str(df.loc[i+y, "LIBELLE"])
                                            poste.sousRubrique_id=le_Srubrique.id
                                            db.session.add(poste)
                                            print(le_codePoste)
                                        
                                        y+=1
                                    
                db.session.commit()
              
            else:
                return {"success":False,'message' : "ATTENTION ! LE CANEVAS DU FICHIER N'EST PAS CORRECTE"}

    return {"success":True}


""" def send_whatsapp_msg():

    # Schedule a message for a specific time
    hour = 12
    minute = 0
    kit.sendwhatmsg("+22890275089", "This message is scheduled!") """
    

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

def save_trace(lastUserId,description,action):#permet d'enregistre un element dans la table trace pour le log
    currentdate=datetime.now()
    current_user="Inconnu"
    if(lastUserId):
        current_user=db.session.query(Utilisateur).filter_by(id=lastUserId).first().getNoms()
    new_trace=Trace(dateEnregistrement=currentdate.strftime('%d/%m/%Y'),par=current_user,\
    heureEnregistrement=currentdate.strftime('%H:%M:%S'),description=description,\
    action_=action)
    save_changes(new_trace)

def save_changes(data):
    db.session.merge(data)
    db.session.commit()

def save_changes_rollBack(db):
    try:
        db.session.commit()
    except Exception as e: 
        db.session.rollback()
        return {"success":False}
    
    return {"success":False}

def get_fichier_nom_ou_extension(filename,type):#type=0 ou 1, si 0 nom sinon extension
    return os.path.splitext(filename)[type]

def montant_en_lettre(params):

    return {"success":True,'montant' : num2words(int(params.get("montant")),lang="fr")}


