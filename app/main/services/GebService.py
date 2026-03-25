#GedService regroupe tous les services génériques du package Ged qui sont utilisés dans l'application. Ces services retounent des json qui sont exploités par le front
#Les services GEC font référence à tout traitement en dehors des CRUD de GenericService.py, qui sont fait sur les meubles, etagères, compartiments, conteneurs,documents
# les CRUD concernant les courrier sont directements traités ici
from datetime import datetime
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
from app.main.models.gec.armoire import Armoire
from app.main.models.generic.entite import Entite
from app.main.models.generic.fonction import Fonction
from app.main.models.geb.fournisseur import Fournisseur
from app.main.models.geb.plafond import Plafond
from app.main.models.geb.compte_budgetaire import CompteBudgetaire
from app.main.models.geb.plan_strategique import PlanStrategique
from app.main.models.geb.programme import Programme
""" from app.main.models.geb.programme_lignebudgetaires import ProgrammeLignebudgetaires """
from app.main.models.geb.chapitre import Chapitre
from app.main.models.geb.sous_chapitre import SousChapitre
from app.main.models.geb.besoin import Besoin 
from app.main.models.geb.budget import Budget
from app.main.models.geb.imputation import Imputation
from app.main.models.geb.facture import Facture
from app.main.models.geb.banque import Banque
from app.main.models.geb.fiche_besoin import FicheBesoin  
from app.main.models.geb.details_depense import DetailsDepense
from app.main.models.geb.collectif_budgetaire import CollectifBudgetaire 
from app.main.models.geb.depense import Depense 
from app.main.models.geb.engagement import Engagement 
from app.main.models.geb.ligne_budgetaire import LigneBudgetaire 
from app.main.models.geb.prevision_budgetaire import PrevisionBudgetaire 
from app.main.models.geb.ligne_prevision_budgetaire import LignePrevisionBudgetaire
from app.main.models.geb.validation import Validation 
from app.main.models.geb.pieces_jointe import PiecesJointe
from app.main.models.geb.ligne_plan_strategique import LignePlanStrategique
from app.main.models.geb.execution_plan_strategique import ExecutionPlanStrategique 
from app.main.models.geb.virement_budgetaire import VirementBudgetaire 
from app.main.models.geb.workflow_ordonnancement import WorkflowOrdonnancement 
from app.main.models.geb.workflow_engagement import WorkflowEngagement
""" from app.main.models.geb.ligne_budgetaire_ligneplanactionXX import LigneBudgetaireLigneplanaction """ 
from app.main.models.generic.parametre import Parametre
from app.main.models.generic.trace import Trace
from app.main.models.generic.etat import Etat
from app.main.models.generic.utilisateur import Utilisateur
from app.main.models.generic.groupe import Groupe
from app.main.models.gec.courrier_arrivee import CourrierArrivee
from app.main.models.generic.interim import Interim



def lister_courrierOfOrdonnancement(params):
   
    courriers=db.session.query(CourrierArrivee).from_statement(text("SELECT a.* \
    FROM gec_courrier_arrivee a inner join geb_facture f on f.courrierArrivee_id=a.id \
    INNER JOIN geb_imputation i on f.imputation_id=i.id where i.id=:idImp" )).params(idImp=params.get("imputation_id")).all()

    CourrierSchema=GenericSchema(CourrierArrivee).add_schema().Schema(many=True)
    
    return jsonify({"success":True,"data":CourrierSchema.dump(courriers)})
    
    



def ajouter_interim(params):
    # Vérifier s'il a ya une intérim en cours par rapport à la période
    interims= db.session.query(Interim).\
    from_statement(text("SELECT * FROM generic_interim WHERE (:dateDebut BETWEEN debut AND fin) or (:dateFin BETWEEN debut AND fin) or (:dateDebut<= debut and :dateFin>= fin)"))\
    .params(dateFin=params.get("fin"),dateDebut=params.get("debut")).all()
    if len(interims)==0:
        new_interim=Interim()
        new_interim=set_instance_attribut(params,new_interim,True)
        interimaire=db.session.query(Utilisateur).filter_by(id=params.get("personneInterim")).first()
        #recuperer l'id de la SE
        user_se= db.session.query(Utilisateur).filter_by(appellation="SE").first()
        
        if user_se and interimaire:
            #transmettre les instanceOrdonnancement et instanceEngagement de la SE à l'intérimaire Et les retirer chez la SE
            lesid_engagements=copy.deepcopy (user_se.instanceEngagement.split("-"))
            for idEngagment in  lesid_engagements:
                if(idEngagment!="" and '-'+idEngagment+'-' not in  interimaire.instanceEngagement):
                    interimaire.instanceEngagement+=idEngagment+"-"
                
                user_se.instanceEngagement=user_se.instanceEngagement.replace('-'+idEngagment+'-','-')
                #remettre l'id de l'interimaire dans les validations en lien avec les engagements en instance
                validationEng=db.session.query(Validation).filter_by(depense_id=idEngagment,utilisateur_id=user_se.id).first()
                if validationEng:
                    validationEng.utilisateur_id=interimaire.id
                    db.session.add(validationEng)
            lesid_ordon=copy.deepcopy (user_se.instanceOrdonnancement.split("-"))
            for idOrdon in  lesid_ordon:
                if(idOrdon!="" and '-'+idOrdon+'-' not in  interimaire.instanceOrdonnancement):
                    interimaire.instanceOrdonnancement+=idOrdon+"-"
                
                user_se.instanceOrdonnancement=user_se.instanceOrdonnancement.replace('-'+idOrdon+'-','-')
                #remettre l'id de la SE dans les validations en lien avec les  ordonnancements en instance
                validationOrd=db.session.query(Validation).filter_by(imputation_id=idOrdon,utilisateur_id=user_se.id).first()
                if validationOrd:
                    validationOrd.utilisateur_id=interimaire.id
                    db.session.add(validationOrd)
                
            #mettre l'interimaire au groupe ORDONNATEUR et y retirer la SE
            groupOrdonnateur=db.session.query(Groupe).filter_by(code="ORD").first()
            if groupOrdonnateur:
                if interimaire not in groupOrdonnateur.utilisateur_collection:
                    groupOrdonnateur.utilisateur_collection.append(interimaire)
                if user_se in groupOrdonnateur.utilisateur_collection:
                    groupOrdonnateur.utilisateur_collection.remove(user_se)
                db.session.add(groupOrdonnateur)
            #mettre l'interimaire au groupe ORDONNANCEMENT==IMPUTATION et y retirer la SE
            groupOrd=db.session.query(Groupe).filter_by(code="VIMP").first()
            if groupOrd:
                if interimaire not in groupOrd.utilisateur_collection:
                    groupOrd.utilisateur_collection.append(interimaire)
                if user_se in groupOrd.utilisateur_collection:
                    groupOrd.utilisateur_collection.remove(user_se)
                db.session.add(groupOrd)
            #mettre l'interimaire au groupe ENGAGEMENT DEPENSE et y retirer la SE
            groupDep=db.session.query(Groupe).filter_by(code="VDEP").first()
            if groupDep:
                if interimaire not in groupDep.utilisateur_collection:
                    groupDep.utilisateur_collection.append(interimaire)
                if user_se in groupDep.utilisateur_collection:
                    groupDep.utilisateur_collection.remove(user_se)
                db.session.add(groupDep)
            #mettre l'interimaire au groupe SE
            groupSE=db.session.query(Groupe).filter_by(code="SE").first()
            if groupSE:
                if interimaire not in groupSE.utilisateur_collection:
                    groupSE.utilisateur_collection.append(interimaire)
                db.session.add(groupSE)
            #donner la fonction SE à l'interimair
            fonctionSE=db.session.query(Fonction).filter_by(code="SE").first()
            if fonctionSE:
               new_interim.codeFonction=interimaire.fonction.code
               interimaire.fonction= fonctionSE

            db.session.add(new_interim)
            db.session.add(user_se)

            try:
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                return {'success': False}
    else:
        return {"success":False,'message' : "ATTENTION ! IL EXISTE DEJA UN INTERIM SUR CETTE PERIODE."}
    return {"success":True}


def annuler_interim(params):
    interim= db.session.query(Interim).filter_by(id=params.get("id"),cloture=0).first()
    #recuperer l'id de la SE
    user_se= db.session.query(Utilisateur).filter_by(appellation="SE").first()
    
    if user_se and interim:
        #remettre les instanceOrdonnancement et instanceEngagement à la SE et les retirer de l'interimaire
        lesid_engagements=copy.deepcopy (interim.utilisateur.instanceEngagement.split("-"))
        for idEngagment in  lesid_engagements:
            if(idEngagment!="" and '-'+str(idEngagment)+'-' not in  user_se.instanceEngagement):
                user_se.instanceEngagement+=str(idEngagment)+"-"
            
            interim.utilisateur.instanceEngagement=interim.utilisateur.instanceEngagement.replace('-'+str(idEngagment)+'-','-')
            #remettre l'id de la SE dans les validations en lien avec les engagements en instance
            validationEng=db.session.query(Validation).filter_by(depense_id=idEngagment,utilisateur_id=interim.personneInterim).first()
            if validationEng:
                validationEng.utilisateur_id=user_se.id
                db.session.add(validationEng)
        lesid_ordon=copy.deepcopy (interim.utilisateur.instanceOrdonnancement.split("-"))
        for idOrdon in  lesid_ordon:
            if(idOrdon!="" and '-'+str(idOrdon)+'-' not in  user_se.instanceOrdonnancement):
                user_se.instanceOrdonnancement+=str(idOrdon)+"-"
            
            interim.utilisateur.instanceOrdonnancement=interim.utilisateur.instanceOrdonnancement.replace('-'+str(idOrdon)+'-','-')
            #remettre l'id de la SE dans les validations en lien avec les  ordonnancements en instance
            validationOrd=db.session.query(Validation).filter_by(imputation_id=idOrdon,utilisateur_id=interim.personneInterim ).first()
            if validationOrd:
                validationOrd.utilisateur_id=user_se.id
                db.session.add(validationOrd)
            
        #RETIRER l'interimaire au groupe ORDONNATEUR et y mettre la SE
        groupOrdonnateur=db.session.query(Groupe).filter_by(code="ORD").first()
        if groupOrdonnateur:
            if interim.utilisateur in groupOrdonnateur.utilisateur_collection:
                groupOrdonnateur.utilisateur_collection.remove(interim.utilisateur)
            if user_se not in groupOrdonnateur.utilisateur_collection:
                groupOrdonnateur.utilisateur_collection.append(user_se)
            db.session.add(groupOrdonnateur)
        #retirer l'interimaire de groupe IMPUTATION==ORDONNANCEMENT et y remettre SE
        groupOrd=db.session.query(Groupe).filter_by(code="VIMP").first()
        if groupOrd:
            if interim.utilisateur in groupOrd.utilisateur_collection:
                groupOrd.utilisateur_collection.remove(interim.utilisateur)
            if user_se not in groupOrd.utilisateur_collection:
                groupOrd.utilisateur_collection.append(user_se)
        #Retirer l'interimaire au groupe ENGAGEMENT DEPENSE et y remettre la SE
        groupDep=db.session.query(Groupe).filter_by(code="VDEP").first()
        if groupDep:
            if interim.utilisateur in groupDep.utilisateur_collection:
                groupDep.utilisateur_collection.remove(interim.utilisateur)
            if user_se not in groupDep.utilisateur_collection:
                groupDep.utilisateur_collection.append(user_se)
            db.session.add(groupDep)
        #retirer l'interimaire du groupe SE
        groupSE=db.session.query(Groupe).filter_by(code="SE").first()
        if groupSE:
            if interim.utilisateur in groupSE.utilisateur_collection:
                groupSE.utilisateur_collection.remove(interim.utilisateur)
        
        #retirer la fonction SE à l'interimaire
        fonctionInterim=db.session.query(Fonction).filter_by(code=interim.codeFonction).first()
        if fonctionInterim:
            interim.utilisateur.fonction= fonctionInterim

        interim.cloture = 2 # SI c'est 2 c'est une annulation
        db.session.add(user_se)
        db.session.add(interim)
        db.session.add(groupOrd)
        db.session.add(groupSE)
        try:
            db.session.commit()
            db.session.query(Interim).filter_by(id =interim.id).delete()
            db.session.commit()
        except Exception as e:
            db.session.rollback()
    else:
        return {"success":False,'message' : "ATTENTION! Une erreure est survenue."}
    return {"success":True}


#permet de générer les écritures d'une imputation
def generer_ecriture(params):
    #SOURCE_FOLDER=Parametre(code="P19").get_valeur()
    imputation=db.session.query(Imputation).filter_by(id=params.get("imputation_id")).first()
    if(imputation):
        if (imputation.statut=="VALIDE"):
            numPiece=[]
            datePiece=[]
            codeJournal=[]
            numCompte=[]
            numFacture=[]
            numEcriture=[]
            libelleEcriture=[]
            debit=[]
            credit=[]
            #debit 
            if (imputation.compteAcompte==""):
                for facture in imputation.facture_collection:
                    for engagement in facture.depense.engagement_collection:
                        
                        numPiece.append(imputation.numeroEcriture.split("/")[0])
                        if(imputation.dateOrdonnancement and imputation.dateOrdonnancement!=""):
                            datePiece.append(datetime.strptime(imputation.dateOrdonnancement[:10],"%d/%m/%Y").strftime('%d%m%y'))
                        else:
                            datePiece.append("")
                        codeJournal.append(imputation.banque.code)
                        numFacture.append(facture.numero)
                        numEcriture.append(imputation.numeroEcriture)
                        libelleEcriture.append(imputation.libelle)
                        numCompte.append(engagement.lignebudgetaire.code)
                        debit.append(int(facture.montant))
                        credit.append(0)
            else:
                numPiece.append(imputation.numeroEcriture.split("/")[0])
                if(imputation.dateOrdonnancement and imputation.dateOrdonnancement!=""):
                    datePiece.append(datetime.strptime(imputation.dateOrdonnancement[:10],"%d/%m/%Y").strftime('%d%m%y'))
                else:
                    datePiece.append("")
                codeJournal.append(imputation.banque.code)
                numFacture.append("")
                numEcriture.append(imputation.numeroEcriture)
                libelleEcriture.append(imputation.libelle)
                numCompte.append(imputation.compteAcompte)
                debit.append(int(imputation.montant))
                credit.append(0)
            #credit
            numPiece.append(imputation.numeroEcriture.split("/")[0])
            if(imputation.dateOrdonnancement and imputation.dateOrdonnancement!=""):
                datePiece.append(datetime.strptime(imputation.dateOrdonnancement[:10],"%d/%m/%Y").strftime('%d%m%y'))
            else:
                datePiece.append("")
            codeJournal.append(imputation.banque.code)
            numFacture.append("")
            numEcriture.append(imputation.numeroEcriture)
            libelleEcriture.append(imputation.libelle)
            numCompte.append(imputation.banque.compteBancaire)
            debit.append(0)
            credit.append(int(imputation.montant))
        else:
            return {"success":False,'message' : "ATTENTION ! ORDONNANCEMENT NON ENCORE VALIDE."}

        df = pd.DataFrame({'N° pièce': numPiece,'Date pièce': datePiece,'Code journal': codeJournal,'N° Compte général':numCompte,'Numéro facture': numFacture, \
                        'Référence': numEcriture,'Libellé écriture':libelleEcriture,'Débit':debit,'Crédit':credit})
        
        
        buffer = io.BytesIO()
        df.to_csv(buffer,  header=None, index=None, sep='\t', mode='a')
        buffer.seek(0)

    
    return send_file(
        buffer,
        as_attachment=True,
        download_name='Imputation.txt',
        mimetype='text/plain'
    )


#importation des fiches de suivi budgetaire et du budget
def importer_budget (params):
    budget=db.session.query(Budget).filter_by(id=params.form.get("budget_id")).first()
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.form.get("utilisateurId")).first()
    if 'fichiers[]' not in params.files: # on verifie si l'url contient des fichier et on les recupere
        return {"success":False}
    
    # si le budget etait importé, on rénititalise les ligne budgetaire et on supprime les engagement et depenses
    if(budget.importe==1):
        budget.statut="PROJET"
        for depense in budget.depense_collection:
            for engagement in depense.engagement_collection:
                db.session.query(Engagement).filter_by(id =engagement.id).delete()    
        db.session.query(Depense).filter_by(budget_id =budget.id).delete()
        db.session.commit()
        reset_all_ligne_budgetaires_importe(budget,l_utilisateur)

    if(budget.statut in ['CLOTURE','VALIDE']):
        #mise à jour du budget
        budget.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> ERREUR '+\
        ' </font> <font color="#256FBC">Attention ! Le budget est déjà validé ou clôturé</font>.<br/><br/>'
        save_changes(budget)
        return {"success":False}
    
    if(budget.montant>0 and budget.importe==0):
        budget.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> ERREUR '+\
        ' </font> <font color="#256FBC">Attention ! Seul un  budget vierge peut être importé </font>.<br/><br/>'
        save_changes(budget)
        return {"success":False}
    
    fichiers  = params.files.getlist('fichiers[]')
    budget.importe=1
    budget.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red">  '+\
        ' </font> <font color="#256FBC">Importation du budget </font>.<br/><br/>'
    
    save_changes(budget)
    for file in fichiers: # pour chaque fichier on recupere le contenu, si la première ligne commence par NOM
        if file:
            warnings.filterwarnings('ignore')
            wrkbk = openpyxl.load_workbook(file,data_only=True)
            #on parcour les feuilles du ficher excel 
            for sheetName in wrkbk.sheetnames:           
                sh = wrkbk[sheetName]
                #on vérifie si la ligne budgetaire existe
                lignebudgetaire=db.session.query(LigneBudgetaire).filter_by(code=sheetName,budget_id=budget.id).first()  
                if(lignebudgetaire) : 
                    if(sh.cell(3, 11).value):
                        lignebudgetaire.montant=float(sh.cell(3, 11).value)
                    if(sh.cell(4, 11).value):
                        lignebudgetaire.cumulCollectif=float(sh.cell(4, 11).value)
                    if(sh.cell(5, 11).value):
                        lignebudgetaire.montantDefinitif=float(sh.cell(5, 11).value)
                    #mise à jour du budget
                    if(isinstance(lignebudgetaire.montant,float)):
                        lignebudgetaire.budget.montant+=lignebudgetaire.montantDefinitif
                    else:
                        lignebudgetaire.budget.montant+=float(lignebudgetaire.montantDefinitif)
                    
                    #save_changes(lignebudgetaire)
                    #On récupere les lignes de depense
                    df = pd.read_excel(file, sheetName, skiprows=7)
                    #remplacer NA par ''
                    df.fillna('', inplace=True)
                    for i in range(len(df)):
                        if(df.loc[i, "Montant engagé"]!=""):
                            nomFournisseur=str(df.loc[i, "Nom & prénom ou Raison sociale du Fournisseur"])
                            if(nomFournisseur.strip()==""): #si la colonne est vide, c'est un client divers
                                nomFournisseur="Client divers"
                            #on vérifie si le fournisseur existe, sinon on le crée
                            fournisseur=db.session.query(Fournisseur).filter_by(nom=nomFournisseur).first()
                            
                            if(not fournisseur):#
                                newFournisseur=Fournisseur()
                                newFournisseur.nom=nomFournisseur
                                db.session.add(newFournisseur)
                                db.session.commit()
                                fournisseur=newFournisseur
                            #on crée la depense
                            depense=Depense()
                            if(str(df.loc[i, "N° Bon de commande"])):
                                depense.numeroBonDeCommande="BC"+str(int(df.loc[i, "N° Bon de commande"])).zfill(4)+"-"+str(budget.annee)
                            depense.libelle=str(df.loc[i, "Objet de la dépense"])
                            depense.statut="VALIDE"
                            depense.importe=1
                            depense.budget_id=budget.id
                            depense.dateEnregistrement=datetime.now().strftime('%d/%m/%Y %H:%M:%S')
                            depense.fournisseur_id=fournisseur.id
                            depense.montant=0
                            depense.montant=float(str(df.loc[i, "Montant engagé"]))
                            depense.montantEnLettre=num2words(depense.montant,lang="fr").capitalize()
                            try:
                                depense.dateRealisation=datetime.fromisoformat(str(df.loc[i, "Date"])).strftime('%d/%m/%Y')
                                depense.dateValidation=datetime.fromisoformat(str(df.loc[i, "Date"])).strftime('%Y/%m/%d')
                            except:
                                depense.dateRealisation=datetime(budget.annee,12,31).strftime('%d/%m/%Y')
                                depense.dateValidation=datetime(budget.annee,12,31).strftime('%Y/%m/%d')
                            
                            db.session.add(depense)
                            db.session.commit()
                            #on cree l'engagement
                            engagement=Engagement()
                            engagement.importe=1
                            if(str(df.loc[i, "N° Bon d'engagement"]).strip()):
                                try:
                                    engagement.reference=str(int(df.loc[i, "N° Bon d'engagement"])).zfill(4)+"/E/"+str(budget.annee)
                                except:
                                    engagement.reference=""
                            engagement.Depense_id=depense.id
                            engagement.montant=0
                            engagement.montant=float(str(df.loc[i, "Montant engagé"]))
                            engagement.dateEnregistrement=datetime.now().strftime('%d/%m/%Y %H:%M:%S')
                            engagement.LigneBudgetaire_id=lignebudgetaire.id
                            
                            if(str(df.loc[i, "Cumul des engagements"])!=""):
                                engagement.cumulEngagement=float(str(df.loc[i, "Cumul des engagements"]))
                            if(str(df.loc[i, "Crédit disponible"])!=""):
                                engagement.creditRestant=float(str(df.loc[i, "Crédit disponible"]))
                            db.session.add(engagement)
                            db.session.commit() 
                            #on met à jour la ligne budgetaire
                            lignebudgetaire.cumulEngagement+=engagement.montant
                            lignebudgetaire.creditRestant=engagement.creditRestant
                
                    
                    #lignebudgetaire.budget.trace=""
                    save_changes(lignebudgetaire)
    budget.statut="VALIDE"
    save_changes(budget)

    return {"success":True}


#importation des sous compte et compte
def importer_compte (params):
    if 'fichiers[]' not in params.files: # on verifie si l'url contient des fichier et on les recupere
        return {"success":False}
    fichiers  = params.files.getlist('fichiers[]')
    for file in fichiers: # pour chaque fichier on recupere le contenu, si la première ligne commence par NOM
        if file:
            df = pd.read_excel(file, 'SOUS CHAPITRE')
            df2 = pd.read_excel(file, 'COMPTE')
            #remplacer NA par ''
            df.fillna('', inplace=True)
            df2.fillna('', inplace=True) 
            #SOUS CHAPITRE              
            for i in range(len(df)):
                if(df.loc[i, "CODE"]): 
                    #recuperation du chapitre
                    le_code=str(df.loc[i, "CODE"])
                    #on verifie si le sous chapitre existe
                    le_souschapitre=db.session.query(SousChapitre).filter_by(code=le_code).first()
                    if(not le_souschapitre):
                        chapitre=db.session.query(Chapitre).filter_by(code=le_code[0:2]).first()
                        if(chapitre):
                            souschapitre=SousChapitre()
                            souschapitre.chapitre_id=chapitre.id
                            souschapitre.code=le_code
                            souschapitre.libelle=str(df.loc[i, "LIBELLE"])
                            db.session.add(souschapitre)               
            db.session.commit()
            #COMPTE
            for i in range(len(df2)):
                if(df2.loc[i, "CODE"]): 
                    #recuperation du sous chapitre
                    le_code=str(df2.loc[i, "CODE"])
                    #on verifie si le compte existe
                    le_compte=db.session.query(CompteBudgetaire).filter_by(code=le_code).first()
                    if(not le_compte):
                        souschapitre=db.session.query(SousChapitre).filter_by(code=le_code[0:3]).first()
                        if(souschapitre):
                            compte=CompteBudgetaire()
                            compte.sousChapitre_id=souschapitre.id
                            compte.code=le_code
                            compte.libelle=str(df2.loc[i, "LIBELLE"])
                            db.session.add(compte)               
            db.session.commit()
                
    return {"success":True}

#importation des prevision par fichier excel
def importer_previsions (params):
    """ print("eeeeeeeeeeeeeeeeeeee") 
    print(params.form) """
    budget=db.session.query(Budget).filter_by(id=params.form.get("budget_id")).first()
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.form.get("utilisateurId")).first()
    if 'fichiers[]' not in params.files: # on verifie si l'url contient des fichier et on les recupere
        return {"success":False}
    if(budget.statut in ['CLOTURE','VALIDE']):
        return {"success":False,'message' : "ATTENTION ! LE BUDGET ET DEJA VALIDE OU CLOTURE"}
     
    
    fichiers  = params.files.getlist('fichiers[]')
    for file in fichiers: # pour chaque fichier on recupere le contenu, si la première ligne commence par NOM
        if file:
            warnings.filterwarnings('ignore')
            wrkbk = openpyxl.load_workbook(file)  
            sh = wrkbk.worksheets[0]
            if(sh.cell(1, 1).value and sh.cell(1, 2).value and sh.cell(1, 1).value.strip()=='NOM :' and sh.cell(1, 2).value.strip()!=''): 
                df = pd.read_excel(file, 'BESIONS', skiprows=1)
                #remplacer NA par ''
                df.fillna('', inplace=True)
                besoin=FicheBesoin()
                besoin.nom=sh.cell(1, 2).value.strip()
                employe=besoin.getUtilisateur()                
                if(employe):
                    
                    #on efface les ancienne prevision
                    besoin.EffacerAnciennePrevision(budget.id,employe.id)
                    for i in range(len(df)):
                        if(df.loc[i, "NATURE"]): #s'il existe un besoins sur la ligne
                            if(df.loc[i, "NATURE"]=="Intitulé"):#recuperation de la prevision et insertion dans la bd
                                if(df.loc[i, "COMPTE"]!=""):
                                    #recuperation du compte
                                    besoin=db.session.query(Besoin).filter_by(libelle=df.loc[i, "COMPTE"]).first()
                                    if(besoin):
                                        prevision=PrevisionBudgetaire()
                                        prevision.employe_id=employe.id
                                        prevision.compteBudgetaire_id=besoin.compteBudgetaire_id
                                        prevision.utilisateur_id=l_utilisateur.id
                                        prevision.budget_id=budget.id
                                        prevision.typeBesoin=df.loc[i, "COMPTE"]
                                        prevision.designation=df.loc[i, "DESIGNATION"]
                                        prevision.set_quantite_prix_montant(df.loc[i, "QUANTITE"],df.loc[i, "PRIX UNITAIRE"],df.loc[i, "MONTANT"])                             
                                        prevision.observations=df.loc[i, "OBSERVATIONS"]
                                        prevision.possedeDetails=0
                                        prevision.statut="PROJET"
                                        if(df.loc[i+1, "NATURE"]=="Détails"):
                                            prevision.possedeDetails=1
                                            prevision.quantite=1
                                        db.session.add(prevision)
                                        db.session.commit()
                                        # si la prevision possède des détails
                                        if(prevision.possedeDetails==1):
                                            y=1
                                            montantPrevision=0
                                            while(i+y<len(df)-1 and df.loc[i+y, "NATURE"]=="Détails"  ):
                                                lignePrevision=LignePrevisionBudgetaire()
                                                lignePrevision.previsionBudgetaire_id=prevision.id
                                                lignePrevision.designation=df.loc[i+y, "DESIGNATION"]
                                                lignePrevision.set_quantite_prix_montant(df.loc[i+y, "QUANTITE"],df.loc[i+y, "PRIX UNITAIRE"],df.loc[i+y, "MONTANT"])
                                                lignePrevision.observations=df.loc[i+y, "OBSERVATIONS"]
                                                montantPrevision+=lignePrevision.montant
                                                db.session.add(lignePrevision)
                                                y+=1
                                            prevision.montant=montantPrevision
                                            prevision.prixUnitaire=montantPrevision
                                            db.session.merge(prevision)
                                            db.session.commit()
                
                else:
                    return {"success":False,'message' : "ATTENTION ! LE NOM DU PERSONNEL SPECIFIE N'EXISTE PAS"}
            else:
                return {"success":False,'message' : "ATTENTION ! LE CANEVAS DU FICHIER N'EST PAS CORRECTE"}

    return {"success":True}

#importation des prevision de comptes spécifiques par fichier excel
def importer_autres_previsions (params):
    """ print("eeeeeeeeeeeeeeeeee")
    print(params.form) """
    budget=db.session.query(Budget).filter_by(id=params.form.get("budget_id")).first()
    compte=db.session.query(CompteBudgetaire).filter_by(id=params.form.get("compteBudgetaire_id")).first()
    ligneBudgetaire=db.session.query(LigneBudgetaire).filter_by(compteBudgetaire_id=params.form.get("compteBudgetaire_id"),budget_id=budget.id).first()
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.form.get("utilisateurId")).first()
    if 'fichiers[]' not in params.files: # on verifie si l'url contient des fichier et on les recupere
        return {"success":False}
    if(budget.statut in ['CLOTURE','VALIDE']):
        return {"success":False,'message' : "ATTENTION ! LE BUDGET EST DEJA VALIDE OU CLOTURE"}
    if(not compte):
        return {"success":False,'message' : "ATTENTION ! LE COMPTE N'EXISTE PAS"}
   
    fichiers  = params.files.getlist('fichiers[]')
    for file in fichiers: # pour chaque fichier on recupere le contenu, si la première ligne commence par NOM
        if file:
            warnings.filterwarnings('ignore')
            df = pd.read_excel(file,  skiprows=4) #par convention les entetes demarrent à la cinquième ligne
            #remplacer NA par ''
            df.fillna('', inplace=True)
            #recuperation des entete de colonne
            nature= df.columns.ravel()[0]
            designation= df.columns.ravel()[1]
            quantite= df.columns.ravel()[2]
            prixUnitaire= df.columns.ravel()[3]
            montant= df.columns.ravel()[4]
            #on test si la premiere colone de l'entete contient le terme "intitulé"
            if("NATURE" in nature.upper()):
                #on efface les anciennes previsions de ce compte
                compte.EffacerAnciennePrevision(budget.id)
                ligneBudgetaire.montant=0
                for i in range(len(df)):
                    if(df.loc[i, "NATURE"]): #s'il existe un besoins sur la ligne
                        la_nature=str(df.loc[i, "NATURE"])
                        if(la_nature=="Intitulé"):#recuperation de la prevision et insertion dans la bd
                            prevision=PrevisionBudgetaire()
                            prevision.utilisateur_id=l_utilisateur.id
                            prevision.budget_id=budget.id
                            prevision.estAutrePrevision=1
                            prevision.statut="VALIDE"
                            prevision.compteBudgetaire_id=compte.id
                            prevision.designation=df.loc[i, designation]
                            prevision.set_quantite_prix_montant(df.loc[i, quantite],df.loc[i, prixUnitaire],df.loc[i, montant])    
                            prevision.possedeDetails=0
                            if(str(df.loc[i+1, "NATURE"])=="Détails"):
                                prevision.possedeDetails=1
                                prevision.quantite=1
                            db.session.add(prevision)
                            db.session.commit()
                            # si la prevision possède des détails
                            if(prevision.possedeDetails==1):
                                y=1
                                montantPrevision=0
                                while(str(df.loc[i+y, "NATURE"])=="Détails" and i+y<len(df)-1 ):
                                    lignePrevision=LignePrevisionBudgetaire()
                                    lignePrevision.previsionBudgetaire_id=prevision.id
                                    lignePrevision.designation=df.loc[i+y, designation]
                                    lignePrevision.set_quantite_prix_montant(df.loc[i+y, quantite],df.loc[i+y, prixUnitaire],df.loc[i+y, montant])
                                    montantPrevision+=lignePrevision.montant
                                    db.session.add(lignePrevision)
                                    y+=1
                                prevision.montant=montantPrevision
                                prevision.prixUnitaire=montantPrevision
                                db.session.merge(prevision)
                                """ #calcul de la ligne budgetaire
                                if(ligneBudgetaire):
                                    ligneBudgetaire.montant+=montantPrevision
                                    db.session.merge(ligneBudgetaire) """
                                
                                db.session.commit()
                #Mise à jour du montant de budget
                #update_montantBudge(budget)                   

            else:                    
                {"success":False,'message' : "ATTENTION ! LE CANEVAS DU FICHIER N'EST PAS CORRECT"} 

    return {"success":True}

#importation de plan strategique
def importer_plan_strategique (params):
    """ print("eeeeeeeeeeeeeeee")
    print(params.form) """
    planstrategique=db.session.query(PlanStrategique).filter_by(id=params.form.get("planStrategique_id")).first()
    if(planstrategique):
        if 'fichiers[]' not in params.files: # on verifie si l'url contient des fichier et on les recupere
            return {"success":False}
        fichiers  = params.files.getlist('fichiers[]')
        #si des ligne du plan existent on les supprime
        for ligne in planstrategique.ligneplanstrategique_collection:
            db.session.query(LignePlanStrategique).filter_by(id =ligne.id).delete()
        db.session.commit()

        for file in fichiers: # pour chaque fichier on recupere le contenu, si la première ligne commence par NOM
            if file:
                df = pd.read_excel(file,skiprows=1)
                #remplacer NA par ''
                df.fillna('', inplace=True)
                annees= df.columns.ravel()[4:]
                for row in df.itertuples():
                    lignePlan=LignePlanStrategique()
                    lignePlan.id=None
                    lignePlan.planStrategique_id=planstrategique.id
                    if(row[1]!=""): 
                        lignePlan.code=str(row[1])
                    if(row[2]!=""): 
                        lignePlan.axeStrategique=str(row[2])
                    if(row[3]!=""): 
                        lignePlan.objectif=str(row[3])
                    if(row[4]!=""): 
                        lignePlan.activite=str(row[4])
                    """ if(row[5]!=""): 
                        lignePlan.acteur=str(row[5])
                    if(row[6]!=""): 
                        lignePlan.resultat=str(row[6])
                    if(row[7]!=""): 
                        lignePlan.indicateur=str(row[7]) """
                    db.session.add(lignePlan)
                    db.session.commit()
                    #executionBudget à partir des années dans le fichier
                    i=4
                    lignePlan.montantsActivite=""
                    for annee in annees :
                        i+=1
                        montantPrevision=0
                        if(row[i]!=""):
                            montantPrevision=float(row[i])
                        else:
                            montantPrevision=0
                        lignePlan.montantPrevision+=montantPrevision
                        lignePlan.montantsActivite+=str(annee)+"-"+str(montantPrevision)+","
                        """ exectution=ExecutionPlanStrategique()
                        exectution.lignePlanStrategique_id =lignePlan.id
                        exectution.annee=int(annee)
                        exectution.activite=lignePlan.activite
                        exectution.objectif=lignePlan.objectif
                        exectution.axeStrategique=lignePlan.axeStrategique
                        exectution.acteur=lignePlan.acteur
                        exectution.resultat=lignePlan.resultat
                        exectution.indicateur=lignePlan.indicateur
                        exectution.observations=lignePlan.observations
                        exectution.montantRealisation=0
                        if(row[i]!=""):
                            exectution.montantPrevision=float(row[i])
                        else:
                            exectution.montantPrevision=0
                        lignePlan.montantPrevision+=exectution.montantPrevision
                        lignePlan.montantsActivite+=str(annee)+"-"+str(exectution.montantPrevision)+","
                        db.session.add(exectution) """
                    db.session.add(lignePlan)                               
                    db.session.commit()

    return {"success":True}

#permet de reporter les crédit restants de l'année N-1 sur les lignes de l'année en cours
def report_ligne(params):
    """ print("eeeeeeeeeee")
    print(params) """
    budget=db.session.query(Budget).filter_by(id=params.get("id")).first()
    if(budget):
        #récupération du budget année N-1
        budgetPrecedent=db.session.query(Budget).filter_by(annee=budget.annee-1).first()

        if(budgetPrecedent):
            lesLignePrecedente=budgetPrecedent.lignebudgetaire_collection
            for ligne in budget.lignebudgetaire_collection:
                ligne.montantReport=0
                lignePrecedente=filter(lambda l: l.code == ligne.code, lesLignePrecedente)
                if(lignePrecedente):
                    ligne.montantReport=list(lignePrecedente)[0].creditRestant
                    db.session.add(ligne)
                
            try:
                db.session.commit()
            except Exception as e: 
                {"success":False}

    return {"success":True}
#une fois que l'activité est réalisée, cette fonction permet de mettre à jour le statut des ligneplanstratégique et des executionplanstrategique
def changer_statut_lignePlan(params):
    """ print("eeeeeeeeeee")
    print(params) """
    ligne=db.session.query(LignePlanStrategique).filter_by(id=params.get("id")).first()
    if(ligne):
        ligne.statut=int(params.get("statut"))
        for action in ligne.executionplanstrategique_collection:
            action.statut= ligne.statut
            db.session.add(action)
        
        db.session.add(ligne)
        try:           
            db.session.commit()
        except Exception as e: 
            {"success":False}

    return {"success":True}

def changer_Statut_PlanAction(params):
    paction=db.session.query(ExecutionPlanStrategique).filter_by(id=params.get("id")).first()
    if(paction):
        paction.statut=int(params.get("statut"))
        db.session.add(paction)
        try:           
            db.session.commit()
        except Exception as e: 
            {"success":False}

    return {"success":True}

#permet de rattacher un courrier à une facture
def rattacher_courrierFacture(params):
    facture=db.session.query(Facture).filter_by(id=params.get("factureId")).first()
    if(facture):
        facture.courrierArrivee_id=int(params.get("courrierId"))
        db.session.add(facture)
        
        try:
            db.session.commit()
        except Exception as e: 
            {"success":False} 

    return {"success":True}

#affectation des ligne du plan d'action (activités) aux lignes budgétaires
""" def affect_lignePlanstrategiques_ligneBudgetaire(params):
    #recuperation des infos du front   
    activiteIds=params.get("activiteIds").split(',') 
    ligneBudgetaireId=int(params.get("ligneBudgetaireId"))
    montants=params.get("montants").split(',')    
    cmpte=0
    #suppression des activités (lignePlanstrategique) de cette ligneBudgetaire
    db.session.query(LigneBudgetaireLigneplanaction).filter_by(ligneBudgetaire_id=ligneBudgetaireId).delete()
    save_changes_rollBack(db)
    
    for executionPlanStrategique_id in activiteIds:
        la_ligneBudgetaireLigneplanAction=LigneBudgetaireLigneplanaction()
        la_ligneBudgetaireLigneplanAction.ligneBudgetaire_id=ligneBudgetaireId
        la_ligneBudgetaireLigneplanAction.lignePlanAction_id	=int(executionPlanStrategique_id)
        la_ligneBudgetaireLigneplanAction.montant=float(montants[cmpte])
        db.session.add(la_ligneBudgetaireLigneplanAction)
        cmpte+=1

    try:
        db.session.commit()
    except Exception as e: 
        return {"success":False}


    return {"success":True} """

#affectation des ligne du plan stategique (activités) aux lignes budgétaires
""" def modifier_programmes_ligne(params):
 
    #recuperation des infos du front   
    programmeIds=params.get("programmeIds").split(',') 
    ligneBudgetaireId=int(params.get("ligneBudgetaireId"))
    montants=params.get("montants").split(',')    
    cmpte=0
    
    for id in programmeIds:
        leProgrammeligne=db.session.query(ProgrammeLignebudgetaires).filter(ProgrammeLignebudgetaires.ligneBudgetaire_id==ligneBudgetaireId,ProgrammeLignebudgetaires.programme_id==id).first()
        if(leProgrammeligne):
            leProgrammeligne.montant=float(montants[cmpte])
            db.session.merge(leProgrammeligne)
        cmpte+=1

    try:
        db.session.commit()
    except Exception as e: 
        return {"success":False}


    return {"success":True} """


#affectation de plan stategique au budget et génération des lignes de plan pour le budget
def affect_plan_startegique_budget(params):   
    """ planstrategique=db.session.query(PlanStrategique).filter_by(id=params.get("planStrategiqueId")).first()
    for l_id in params.get("ids").split(','):
        budget=db.session.query(Budget).filter_by(id=l_id).first()
        if(budget and planstrategique):
            #si le budget possède des ligne du planstratégique, on les supprime
            if(budget.budgetligneplanstrategiques_collection):
                for budgetligne in budget.budgetligneplanstrategiques_collection:
                    db.session.query(BudgetLignePlanStrategiques).filter_by(id =budgetligne.id).delete()
                db.session.commit()
            #on crée de nouvelles lignes pour pour le budget
            budget.planStrategique_id=planstrategique.id
            for ligne in planstrategique.ligneplanstrategique_collection:
                budgetLignePlan=BudgetLignePlanStrategiques()
                budgetLignePlan.id=None
                budgetLignePlan.LignePlanStrategique_id=ligne.id
                budgetLignePlan.Budget_id =budget.id
                db.session.add(budgetLignePlan)

            db.session.add(budget)
            db.session.commit() """


    return {"success":True}

# affectation des programme aux ligne du plan d'action (execution plan stratégique)
def affect_programme_ExecutionPlanstrategique(params):
    """ print("zzzzzzzzzzzzzzzzzzzzzzzzz")
    print(params) """
    programmeId=params.get("programmeId")
    ids=params.get("ids")
    for l_id in ids.split(','):
        LigneplanAction=db.session.query(ExecutionPlanStrategique).filter_by(id=l_id).first()
        LigneplanAction.programme_id=programmeId
        db.session.add(LigneplanAction)
              
    save_changes_rollBack(db)
    

        
    return {"success":True}

# affectation des activité du plan d'action aux prévision
def affect_ExecutionPlanstrategique_previsions(params):
    """ print("zzzzzzzzzzzzzzzzzzzzzzzzz")
    print(params) """
    activiteId=params.get("activiteId")
    budget_id=params.get("budgetId")
    ids=params.get("ids")
    for l_id in ids.split(','):
        prevision=db.session.query(PrevisionBudgetaire).filter_by(id=l_id,budget_id=budget_id).first()
        prevision.activite_id=activiteId
        db.session.add(prevision)
              
    save_changes_rollBack(db)

    return {"success":True}

# calcul le total prevision des activité du plan d'action à partir des prévision budgetaires
def appliquer_totalPrevision(params):
    
    sql=text("UPDATE geb_execution_plan_strategique e SET e.montantPrevision=\
            (SELECT sum(`montant`) FROM  `geb_prevision_budgetaire` p  where e.id=p.activite_id and p.budget_id=:b_id) \
            where e.id=:pa_id ") 
    try:
        db.session.execute(sql,{ "pa_id":params.get("pa_id"),"b_id":params.get("budget_id")})
        db.session.commit() 
    except Exception as e:
        db.session.rollback()
        return {'success': False}

    return {"success":True}

# reporter le montant restant de l'activité sur le montant de l'activité de l'année suivante
def reporter_activitesSurBudget(params):
    """ print("zzzzzzzzzzzzzzzzzzzzzzzzz")
    print(params) """
    budget=db.session.query(Budget).filter_by(id=params.get("budgetId")).first()
    if budget:
        ids=params.get("ids")
        for l_id in ids.split(','):
            activiteSuivante=None
            activite=db.session.query(ExecutionPlanStrategique).filter_by(id=l_id).first()
            if activite:
                diff=activite.montantPrevision-activite.montantRealisation
                if diff>0:
                    activiteSuivante=db.session.query(ExecutionPlanStrategique).filter_by(lignePlanStrategique_id=activite.lignePlanStrategique_id,budget_id=budget.id).first()
                    if activiteSuivante:
                        activiteSuivante.montantPrevision+=diff
                        activiteSuivante.programme_id=activite.programme_id
                    else:
                        activiteSuivante=ExecutionPlanStrategique()
                        activiteSuivante.budget_id=budget.id
                        activiteSuivante.annee=budget.annee
                        activiteSuivante.activite=activite.activite
                        activiteSuivante.objectif=activite.objectif
                        activiteSuivante.axeStrategique=activite.axeStrategique
                        activiteSuivante.acteur=activite.acteur
                        activiteSuivante.resultat=activite.resultat
                        activiteSuivante.indicateur=activite.indicateur
                        activiteSuivante.observations=activite.observations
                        activiteSuivante.statut=activite.statut
                        activiteSuivante.programme_id=activite.programme_id
                        activiteSuivante.id=None
                        activiteSuivante.montantPrevision=diff
                    
                    

                    db.session.add(activiteSuivante) 
        save_changes_rollBack(db)

    return {"success":True}

# affectation des programme aux prévision budgetaires
""" def affect_programme_prevision(params):
    print("zzzzzzzzzzzzzzzzzzzzzzzzz")
    print(params)
    programmeId=params.get("programmeId")
    budgetId=params.get("budgetId")
    ids=params.get("ids")
    for l_id in ids.split(','):
        prevision=db.session.query(PrevisionBudgetaire).filter_by(id=l_id).first()
        prevision.programme_id=programmeId
        db.session.add(prevision)
              
    save_changes_rollBack(db)
    
    #mise à jour des programmes lignebudgetaire
    #récupération des prévisions des ligne budgetaire par programme et mise à jour des montant programme par ligne budgetaire
    listePrevision_ligne=db.session.query(PrevisionBudgetaire.montant,PrevisionBudgetaire.programme_id,LigneBudgetaire.id.label("ligneBudgetaire_id"))\
    .join(PrevisionBudgetaire,LigneBudgetaire.compteBudgetaire_id==PrevisionBudgetaire.compteBudgetaire_id)\
    .filter(PrevisionBudgetaire.budget_id==budgetId,LigneBudgetaire.budget_id==budgetId).all()
    #conversion en dataframe et somme des montants par ligneBudgetaire_id
    if(listePrevision_ligne):
        df=pd.DataFrame([{"ligneBudgetaire_id":p.ligneBudgetaire_id,"programme_id":p.programme_id,"montant":p.montant} for p in listePrevision_ligne])       
        df=df.groupby(['ligneBudgetaire_id','programme_id']).sum() #somme des montants en groupant par ligneBudgetaire_id et programme_id
    
        for index, row in df.iterrows():
            programmeligne=db.session.query(ProgrammeLignebudgetaires).filter_by(ligneBudgetaire_id=index[0],programme_id=index[1]).first()
            if(programmeligne):
                programmeligne.montant=row["montant"]
                db.session.add(programmeligne)
        save_changes_rollBack(db)


    #pour les lignes budgetaires qui ne se trouvent que dans un seul programme
    sql=text("SELECT b.id,pl.ligneBudgetaire_id,pl.programme_id,l.montant "\
+"FROM geb_programme_lignebudgetaires pl JOIN geb_ligne_budgetaire l on pl.ligneBudgetaire_id=l.id JOIN geb_budget b on l.budget_id=b.id "\
+"GROUP BY pl.ligneBudgetaire_id HAVING  count(pl.ligneBudgetaire_id)=1 and b.id="+budgetId) 
    #les_programmeligne=db.session.query(ProgrammeLignebudgetaires).from_statement().all()
    
    for ligne in db.session.execute(sql):
        le_programmeligne=db.session.query(ProgrammeLignebudgetaires).filter_by(ligneBudgetaire_id=ligne.ligneBudgetaire_id,programme_id=ligne.programme_id).first()
        if(le_programmeligne):
            le_programmeligne.montant=ligne.montant
            db.session.add(le_programmeligne)
    save_changes_rollBack(db)

        
    return {"success":True} """


# affectation des compte aux prévision budgetaires
def affect_compte_prevision(params):
    compteId=params.get("compteId")
    ids=params.get("ids")
    for l_id in ids.split(','):
        prevision=db.session.query(PrevisionBudgetaire).filter_by(id=l_id).first()
        prevision.compteBudgetaire_id=compteId
        save_changes(prevision)
    
    return {"success":True}

# affectation des comptes aux lignes budgetaires
def affect_compte_budget(params):
    utilisateurId=params.get("utilisateurId")
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=utilisateurId).first()
    budgetId=params.get("budgetId")
    ids=params.get("ids")
    for l_id in ids.split(','):
        le_compte=db.session.query(CompteBudgetaire).filter_by(id=l_id).first()
        #on verifie si la ligne existe  
        la_ligne=db.session.query(LigneBudgetaire).filter_by(budget_id=budgetId,compteBudgetaire_id=le_compte.id).first()
        if(not la_ligne):
            ligne=LigneBudgetaire()
            ligne.totalDepenseRealisee=0
            ligne.cumulEngagement=0
            ligne.montantReel=0
            ligne.montantDefinitif=0
            ligne.creditRestant=0
            ligne.compteBudgetaire_id=le_compte.id
            ligne.budget_id=budgetId                      
            ligne.montant=0
            ligne.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Création de la ligne Budgétaire '+\
            ' </font> par <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'
            save_changes(ligne)
    
    return {"success":True}

#permet d'appliquer les taux de marge aux lignes budgetaires
def appliquer_taux_ligneBudgetaire(params):
    budget_id=None
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("utilisateurId")).first()
    for ligne_id in params.get("ids").split(','):
        ligne=db.session.query(LigneBudgetaire).filter_by(id=ligne_id).first()
        budget_id=ligne.budget_id
        if(ligne):
            if(ligne.tauxApplique=="Non"): #si on n'a jamais appliqué le taux
                ligne.tauxApplique="Oui"
                ligne.tauxMarge=ligne.comptebudgetaire.tauxMarge
                ligne.montant=(ligne.comptebudgetaire.tauxMarge*ligne.montant)/100+ligne.montant
                ligne.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Application du taux de '+str(ligne.tauxMarge)+'% à la ligne Budgétaire '+\
            ' </font> par <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'
                db.session.add(ligne)
            else:
                ligne.montant=ligne.montant/(1+(0.01*ligne.tauxMarge))
                ligne.montant=(ligne.comptebudgetaire.tauxMarge*ligne.montant)/100+ligne.montant
                ligne.tauxMarge=ligne.comptebudgetaire.tauxMarge
                ligne.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Application du taux de '+str(ligne.tauxMarge)+'% à la ligne Budgétaire '+\
            ' </font> par <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'
                db.session.add(ligne)
 
    try:
        db.session.commit()
        budget=db.session.query(Budget).filter_by(id=budget_id).first()
        update_montantBudge(budget)
    except Exception as e:
        db.session.rollback()
        return  {'success': False,'message':"Erreur lors de l'application des taux  !"} 
    
    return {"success":True}

#permet d'enregistrer le budget et de générer les ligne budgetaire. Chaque LB est la somme des montants des prévisions de chaque compte
def save_budget(params):
    utilisateurId=params.get("lastUserId")
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=utilisateurId).first()
    # création du budget
    new_budget=Budget()
    new_budget.url=datetime.now().strftime('%Y%m%d/%H%M%S')+'U'+utilisateurId+".pdf"
    budget_schema=GenericSchema(Budget).add_schema().Schema(many=False)
    db.session.add(set_instance_attribut(params,new_budget,True))
    db.session.commit()
    
    try:#generation des ligne budgetaires
        generer_ligne_budgetaires(new_budget,l_utilisateur)
        #génération de execution budgetaire par le budget crée
        try:
            genererPlanAction(new_budget)
            response_object = {'success': True,'data':budget_schema.dump(new_budget),'message':"Le Budget, les lignes budgétaires et le plan d'action ont été bien générés"}
        except Exception as e:
            print(e)
            response_object = {'success': False,'message':"Le plan d'action n'a pas pu être généré !"}  
    except Exception as e:
        response_object = {'success': False,'message':"Les lignes budgétaires n'ont pas pu être générées !"} 
    
    return response_object

def generer_ligne_budgetaires(le_budget,l_utilisateur):
    #on parcourt le plan comptable et on cree les Ligne Budgtaires
    les_comptes=db.session.query(CompteBudgetaire).filter_by(estCompteBudget='Oui').all()
    for compte in les_comptes:
        la_ligneBudgetaire=LigneBudgetaire()
        la_ligneBudgetaire.compteBudgetaire_id=compte.id
        la_ligneBudgetaire.budget_id=le_budget.id
        la_ligneBudgetaire.code=compte.code  
        la_ligneBudgetaire.seuilConsommation=compte.seuilConsommation
        la_ligneBudgetaire.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Création de la ligne Budgétaire '+\
        ' </font> par <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'
        #sauvegarge BD
        db.session.add(la_ligneBudgetaire)
    db.session.commit()

""" def generer_programme_ligne_budgetaires(le_budget):
    #on parcourt les comptes budgetaires des programmes et on cree les Ligne Budgtaires de ces programme
    les_programme_comptebudgetaires=db.session.query(CompteBudgetaire.geb_programme_comptebudgetaires).all()
    for programmecompte in les_programme_comptebudgetaires:
        la_ligneBudgetaire=db.session.query(LigneBudgetaire).filter_by(compteBudgetaire_id=programmecompte.CompteBudgetaire_id,budget_id=le_budget.id).first()
        programmeLigne=ProgrammeLignebudgetaires()
        programmeLigne.ligneBudgetaire_id=la_ligneBudgetaire.id
        programmeLigne.programme_id= programmecompte.Programme_id 
       
        #sauvegarge BD
        db.session.add(programmeLigne)
    db.session.commit() """

#génération des Execution budgetaire (plan action)
""" def miseAjourPlanAction(le_budget):
    requete = "UPDATE geb_execution_plan_strategique SET budget_id="+str(le_budget.id)+" WHERE annee="+str(le_budget.annee) 
    try:
        db.session.execute(requete)
    except Exception as e:
        print(str(e))
 """
def genererPlanAction(le_budget):
    if(le_budget.planstrategique.ligneplanstrategique_collection):
        for lignePlan in le_budget.planstrategique.ligneplanstrategique_collection:
            execution=ExecutionPlanStrategique()
            execution.lignePlanStrategique_id =lignePlan.id
            execution.code=lignePlan.code
            execution.annee=le_budget.annee
            execution.budget_id=le_budget.id
            execution.activite=lignePlan.activite
            execution.objectif=lignePlan.objectif
            execution.axeStrategique=lignePlan.axeStrategique
            execution.acteur=lignePlan.acteur
            execution.resultat=lignePlan.resultat
            execution.indicateur=lignePlan.indicateur
            execution.observations=lignePlan.observations
            execution.montantRealisation=0
            les_anneeMontant=lignePlan.montantsActivite.split(",")
            for anneeMontant in les_anneeMontant:
                if(str(le_budget.annee)+"-" in anneeMontant):
                    execution.montantPrevision=float(anneeMontant.split("-")[1])

            db.session.add(execution)
        db.session.commit()
        


#mise à jour Execution budgetaire
def delete_budget(params):
    """ print("aaaaaaaaaaaaaaaaaaaaaaa")
    print(params) """
    response_object = {'success': False}
    le_budget=db.session.query(Budget).filter_by(id=params.get("id")).first()

    if le_budget and le_budget.statut=="PROJET":
        
        try:
            """ requete = "DELETE FROM geb_programme_lignebudgetaires  WHERE "\
                " ligneBudgetaire_id IN (SELECT id form  FROM geb_ligne_budgetaire WHERE budget_id="+params.get("id")+");"\
                
            db.session.execute(requete) """
            
            requetel = " DELETE FROM geb_ligne_budgetaire WHERE budget_id=:budget_id"
            requete = "DELETE FROM geb_budget WHERE id=:id" 

            db.session.execute(text(requetel), {"budget_id": int(params.get("id"))})
            db.session.execute(text(requete),{"id": int(params.get("id"))})
            db.session.commit()
            response_object = {'success': True}
        except Exception as e:
            print(str(e))
            db.session.rollback()
    else:
        response_object = {'success': False,'message':"Le bubget est déja validé ou cloturé"}
        
    return response_object

          
def reset_all_ligne_budgetaires_importe(budget,l_utilisateur) :
   
    for ligne in budget.lignebudgetaire_collection:
        ligne.totalDepenseRealisee=0
        ligne.cumulEngagement=0
        ligne.montant=0
        ligne.cumulCollectif=0
        ligne.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> ligne Budgétaire réinitialisée'+\
        ' </font> par <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'
        #sauvegarge BD
        db.session.merge(ligne)  
           
    try:
        db.session.commit()
        update_montantBudge(budget)
    except Exception as e:
        db.session.rollback()
        return  {'success': False} 
    

    return {"success":True}
         
def reset_ligne_budgetaires(params) :
    budget=db.session.query(Budget).filter_by(id=params.get("budget_id")).first()
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("utilisateurId")).first()
    if(budget.statut in ['CLOTURE','VALIDE']):
        return  {'success': False,'message':"Attention ! Le budget est déjà validé ou clôturé."}
    
    for ligne_id in params.get("ids").split(','):
        ligne=db.session.query(LigneBudgetaire).filter_by(id=ligne_id).first()
        if(ligne):
            ligne.totalDepenseRealisee=0
            ligne.cumulEngagement=0
            ligne.montant=0
            ligne.montantReport=0
            ligne.cumulCollectif=0
            ligne.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> ligne Budgétaire réinitialisée'+\
            ' </font> par <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'
            #sauvegarge BD
            db.session.merge(ligne)  
            #on invalide les prevision de la ligne s'il y en a
            les_previsions=db.session.query(PrevisionBudgetaire).filter_by(compteBudgetaire_id=ligne.compteBudgetaire_id,budget_id=budget.id).all()
            if(les_previsions):
                for prevision in les_previsions:
                    prevision.statut="PROJET"
                    db.session.merge(prevision)  

    try:
        db.session.commit()
        update_montantBudge(budget)
    except Exception as e:
        db.session.rollback()
        return  {'success': False} 
    

    return {"success":True}


#permet d'invalider le budget
def invalider_budget(params):
    # si au moins une ligne budgetaire de ce budget a un CreditRestant différent de MontantDefinitif alors, le budget ne peut plus etre invalider car exécution a commencé
    requete="SELECT * FROM geb_ligne_budgetaire WHERE creditRestant<>montantDefinitif AND budget_id=:id"
    totalLigne=db.session.query(LigneBudgetaire).from_statement(text(requete)).params(id=params.get("id")).all()    
    if(len(totalLigne)>0):
        return {"success":False,'message' : "CE BUDGET CONNAIT DEJA UNE EXECUTION ! IL NE PEUT PLUS ETRE INVALIDE"}
    budget=db.session.query(Budget).filter_by(id=params.get("id")).first()
    budget.statut="PROJET"
    
    save_changes(budget)
   


    return {"success":True}

#permet d'enregistre une depense
def save_new_depense(params):
    """ print("zzzzzzzzzzzzzzz")
    print(params) """
    new_depense=Depense()
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("lastUserId")).first()    
    #ne pas permettre une depense si le budget n'est pas validé
    budget=db.session.query(Budget).filter_by(id=params.get('budget_id')).first()
    if(budget.statut=="VALIDE"):
        new_depense=set_instance_attribut(params,new_depense,True)
        new_depense.statut="PROJET"
        new_depense.dateEnregistrement=datetime.now().strftime('%d/%m/%Y %H:%M:%S')
        new_depense.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Engagement '+\
        ' </font> enregistré par <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'
        
        save_changes(new_depense)
    else:
        return {"success":False,'message' : "ATTENTION! LE BUDGET N'EST PAS ENCORE VALIDE OU EST DEJA CLOTURE"}

        
    return {"success":True}

def save_Update_depense(params):
    """ print("zzzzzzzzzzzzzzz")
    print(params) """
    la_Depense =db.session.query(Depense).filter_by(id=params.get('id')).first()
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("lastUserId")).first()    
    if(la_Depense): # en cas de mise à jour
        if(la_Depense.budget.statut=="VALIDE"): 
            #si la depense est en prevision ou rejetee on peut encore la modifier
            if(la_Depense.statut in ["PROJET","REJETE","ANNULE"]):
                exclusion=['fournisseur_id','utilisateur_id','classe','lastUserId']           
                la_Depense, les_modification=set_instance_attribut_updates(la_Depense,True,exclusion,params)   
                la_Depense.trace+='<br/>- <b>Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b>'+\
                    ', <font color="red"> Engagement </font></b> modifié par <font color="#256FBC">'+l_utilisateur.getNoms()+\
                    '</font>.<br/><u>Modifications Effectuées</u> :<br/>'+les_modification+'<br/><br/>'    
                save_changes(la_Depense)
            else:
                return {"success":False,'message' : 'CET ENGAGEMENT EST DEJA SOUMIS OU VALIDE ! SES INFORMATIONS NE PEUVENT PLUS ETRE MODIFIEES !'}
        else:
            return {"success":False,'message' : "ATTENTION! LE BUDGET N'EST PAS ENCORE VALIDE OU EST DEJA CLOTURE"}

    
    return {"success":True}

#annuler une depense
def annuler_depense(params): 
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("utilisateurId")).first()
    depense=db.session.query(Depense).filter_by(id=params.get('depenseId')).first()
    if(depense):
        if(depense.statut!="REALISE"):
            depense.annuler(l_utilisateur,params.get('observations'))
        else:
            return{"success":False,'message' : "Cet Engagement est déjà réalisé !"}       
    else:
        return {"success":False,'message' : "Une erreur est survenue lors de l'annulation !"} 
          
    return {"success":True}

#permet d'enregistre un details de depense
def save_new_details_depense(params):
    messageDisponibilite="LA LIGNE NE POURRAS PAS SUPPORTER CETTE DEPENSE ! <br/> "
    new_Detailsdepense=DetailsDepense()
    creditLigne=0
    la_Depense =db.session.query(Depense).filter_by(id=params.get("Depense_id")).first()
    la_LigneBudgetaire =db.session.query(LigneBudgetaire).filter_by(id=params.get("LigneBudgetaire_id")).first()
    l_utilistateur=  db.session.query(Utilisateur).filter_by(id=params.get('utilisateur_id')).first()
    WfEngagement=WorkflowEngagement()
    
    if(la_Depense and la_LigneBudgetaire and l_utilistateur):
        #on vérifie s'il n'ya pas de collectif non validé sur la ligne
        if(not la_LigneBudgetaire.cheick_collectif_non_valide()):
            #si la depense est en prevision ou rejetee on peut encore la modifier
            if(la_Depense.statut in ["PROJET","REJETE","ANNULE"] or \
            (la_Depense.statut=="SOUMIS" and la_Depense.position in WfEngagement.PositionsUtilisateur(l_utilistateur))):
                new_Detailsdepense=set_instance_attribut(params,new_Detailsdepense,True)
                new_Detailsdepense.dateEnregistrement=datetime.now().strftime('%d/%m/%Y %H:%M:%S')
                new_Detailsdepense.montant=float(new_Detailsdepense.quantite)*float(new_Detailsdepense.prixUnitaire)
                
                #on crée un engagement de la ligne s'il n'existe pas pour cette depense ou on fais une mise à jour s'il existe
                New_engagement=Engagement()
                engagement=db.session.query(Engagement).filter_by(Depense_id=la_Depense.id,LigneBudgetaire_id=la_LigneBudgetaire.id).first()
                if(engagement):  
                    engagement.cumulEngagement=la_LigneBudgetaire.cumulEngagement
                    engagement.montant+=new_Detailsdepense.montant
                    engagement.creditRestant=la_LigneBudgetaire.montantDefinitif-(engagement.cumulEngagement+engagement.montant)
                    creditLigne=engagement.creditRestant
                    if(creditLigne<0):
                        return {"success":False,'message' : messageDisponibilite+"DOTATION : "+str(la_LigneBudgetaire.montantDefinitif)+\
                            " FCFA, CUMULS APRES ENGAGEMENT : "+str(la_LigneBudgetaire.montantDefinitif-creditLigne) +" FCFA"} 
                    save_changes(engagement)
                else:
                    New_engagement.Depense_id=la_Depense.id
                    New_engagement.LigneBudgetaire_id=la_LigneBudgetaire.id 
                    New_engagement.dateEnregistrement=datetime.now().strftime('%d/%m/%Y %H:%M:%S')   
                    New_engagement.cumulEngagement=la_LigneBudgetaire.cumulEngagement
                    New_engagement.montant=new_Detailsdepense.montant
                    New_engagement.creditRestant=la_LigneBudgetaire.montantDefinitif-(New_engagement.cumulEngagement+New_engagement.montant)
                    creditLigne=New_engagement.creditRestant
                    if(creditLigne<0):
                        return {"success":False,'message' : messageDisponibilite+"DOTATION : "+str(la_LigneBudgetaire.montantDefinitif)+\
                            " FCFA, CUMULS APRES ENGAGEMENT : "+str(la_LigneBudgetaire.montantDefinitif-creditLigne) +" FCFA"} 
                    save_changes(New_engagement)
                        
                
                save_changes(new_Detailsdepense)
                #mise à jour montant de la depense par le montant details
                la_Depense.CalculMontant()
                
                save_changes(la_Depense)
                """ if(engagement):
                    save_changes(engagement)
                else:
                    save_changes(New_engagement) """
            else:
                return {"success":False,'message' : 'CET ENGAGEMENT EST DEJA VALIDE OU SOUMIS ! SES INFORMATIONS NE PEUVENT PLUS ETRE MODIFIEES !'}
        else:
            return {"success":False,'message' : "OPERATION IMPOSSIBLE CAR IL EXISTE UN COLLECTIF EN COURS D'APPROBATION SUR LE COMPTE"}   

    return {"success":True}

#permet d'enregistre un details de depense
def delete_details_depense(params):
    detailsDepense =db.session.query(DetailsDepense).filter_by(id=params.get('ids')).first()
    
    if(detailsDepense): # en cas de mise à jour
        OLDdetailsDepense= copy.deepcopy (detailsDepense)  
        #si la depense est en prevision ou rejetee on peut encore la supprimer
        if(detailsDepense.depense.statut in ["PROJET","REJETE","ANNULE"]):
            engagement =db.session.query(Engagement).filter_by(Depense_id=detailsDepense.Depense_id,LigneBudgetaire_id=detailsDepense.LigneBudgetaire_id).first()
            laDepense= detailsDepense.depense
            ligne_id=detailsDepense.LigneBudgetaire_id
            db.session.query(DetailsDepense).filter_by(id=params.get('ids')).delete()           
            
            
            if(engagement):  
                engagement.montant=DetailsDepense().SumParDepenseLigneBudget(laDepense.id,ligne_id)
                #engagement.cumulEngagement=engagement.lignebudgetaire.cumulEngagement
                engagement.creditRestant+=OLDdetailsDepense.montant
                
            laDepense.CalculMontant()
        
            try:
                db.session.commit()
            except Exception :
                db.session.rollback()
                              
        else:
            return {"success":False,'message' : 'CETTE ENGAGEMENT EST DEJA VALIDE OU SOUMIS ! SES INFORMATIONS NE PEUVENT PLUS ETRE SUPPRIMEES !'}

    return {"success":True}


def save_update_details_depense(params):
    messageDisponibilite="LA LIGNE NE POURRAS PAS SUPPORTER CETTE DEPENSE ! <br/> "
    variationMontantDetail=0
    WfEngagement=WorkflowEngagement()
    detailsDepense =db.session.query(DetailsDepense).filter_by(id=params.get('id')).first() 
    l_utilistateur=  db.session.query(Utilisateur).filter_by(id=params.get('utilisateur_id')).first()
 
    if(detailsDepense and l_utilistateur): # en cas de mise à jour
        #si la depense est en prevision ou rejetee on peut encore la modifier
        if(detailsDepense.depense.statut in ["PROJET","REJETE","ANNULE"]) or \
        (detailsDepense.depense.statut=="SOUMIS" and detailsDepense.depense.position in WfEngagement.PositionsUtilisateur(l_utilistateur)):           
            OLDdetailsDepense= copy.deepcopy (detailsDepense)
            detailsDepense=set_instance_attribut(params,detailsDepense,False)
            detailsDepense.montant=float(detailsDepense.quantite)*float(detailsDepense.prixUnitaire)
                
            New_engagement=Engagement()
            engagement =db.session.query(Engagement).filter_by(Depense_id=detailsDepense.Depense_id,LigneBudgetaire_id=detailsDepense.LigneBudgetaire_id).first()
            #si la ligne budgetaire a changé            
            if((int(detailsDepense.LigneBudgetaire_id)!=int(OLDdetailsDepense.LigneBudgetaire_id))):
                la_LigneBudgetaire=db.session.query(LigneBudgetaire).filter_by(id=detailsDepense.LigneBudgetaire_id).first()
                #on vérifie s'il n'ya pas de collectif non validé sur la nouvelle ligne
                if(not la_LigneBudgetaire.cheick_collectif_non_valide()):
                    OLDengagement =db.session.query(Engagement).filter_by(Depense_id=OLDdetailsDepense.Depense_id,LigneBudgetaire_id=OLDdetailsDepense.LigneBudgetaire_id).first()
                    
                    if(estVariation_montant(OLDdetailsDepense,detailsDepense)):
                        variationMontantDetail=OLDdetailsDepense.montant
                    else:
                        variationMontantDetail=detailsDepense.montant
                    
                    if(OLDengagement):
                        OLDengagement.cumulEngagement=OLDengagement.lignebudgetaire.cumulEngagement
                        OLDengagement.montant-=variationMontantDetail
                        OLDengagement.creditRestant=OLDengagement.lignebudgetaire.montantDefinitif-(OLDengagement.cumulEngagement+OLDengagement.montant) 
                                       

                    if(engagement):
                        engagement.cumulEngagement=engagement.lignebudgetaire.cumulEngagement
                        engagement.montant=DetailsDepense().SumParDepenseLigneBudget(detailsDepense.Depense_id,detailsDepense.LigneBudgetaire_id)
                        engagement.creditRestant=engagement.lignebudgetaire.montantDefinitif-(engagement.cumulEngagement+engagement.montant)	
                       
                    else:
                        
                        New_engagement.Depense_id=detailsDepense.Depense_id
                        New_engagement.LigneBudgetaire_id=detailsDepense.LigneBudgetaire_id 
                        New_engagement.dateEnregistrement=datetime.now().strftime('%d/%m/%Y %H:%M:%S')   
                        New_engagement.cumulEngagement=la_LigneBudgetaire.cumulEngagement
                        New_engagement.montant=detailsDepense.montant
                        New_engagement.creditRestant=la_LigneBudgetaire.montantDefinitif-(New_engagement.cumulEngagement+New_engagement.montant)
                        if(New_engagement.creditRestant<0):
                            return {"success":False,'message' : messageDisponibilite+"DOTATION : "+str(la_LigneBudgetaire.montantDefinitif)+\
                                    " FCFA, CUMULS APRES ENGAGEMENT : "+str(New_engagement.cumulEngagement+New_engagement.montant)+" FCFA"}
                        save_changes(New_engagement)    
                else:
                    return {"success":False,'message' : "OPERATION IMPOSSIBLE CAR IL EXISTE UN COLLECTIF EN COURS D'APPROBATION SUR CE NOUVEAU COMPTE"} 

            else:
                if(engagement):
                    engagement.montant=DetailsDepense().SumParDepenseLigneBudget(detailsDepense.Depense_id,detailsDepense.LigneBudgetaire_id)
                    engagement.cumulEngagement=engagement.lignebudgetaire.cumulEngagement
                    engagement.creditRestant=engagement.lignebudgetaire.montantDefinitif-(engagement.cumulEngagement+engagement.montant)        
                    

            if(engagement and engagement.creditRestant<0):
                return {"success":False,'message' : messageDisponibilite+"DOTATION : "+str(engagement.lignebudgetaire.montantDefinitif)+\
                        " FCFA, CUMULS APRES ENGAGEMENT : "+str(engagement.cumulEngagement+engagement.montant)+" FCFA"}   
            save_changes(engagement)
            save_changes(detailsDepense) 
            detailsDepense.depense.CalculMontant()
            save_changes(detailsDepense)
                              
        else:
            return {"success":False,'message' : 'CET ENGAGEMENT EST DEJA VALIDE OU SOUMIS ! SES INFORMATIONS NE PEUVENT PLUS ETRE MODIFIEES !'}

    
    return {"success":True}


#permet de soumettre une depense
def soumettre_depense(params):
    canSoumettre=True
    message="Vous ne pouvez pas soumettre cette engagement car il manque de crédit sur les lignes suivantes: <br/>"
    depense=db.session.query(Depense).filter_by(id=params.get('id')).first()
    if(depense.canbeModified()):
        utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("utilisateurId")).first()
        groupeValidateur=db.session.query(Groupe).filter_by(code=Parametre(code="P21").get_valeur()).first() 
        #recalcul des montant des engagments
        for engagement in depense.engagement_collection:
            engagement.creditRestant=engagement.lignebudgetaire.montantDefinitif-(engagement.lignebudgetaire.cumulEngagement+engagement.montant)        
            if(engagement.creditRestant<0):
                canSoumettre=False
                message+=engagement.lignebudgetaire.comptebudgetaire.code+"<br/>"
            
        #s'il ya un engagment dont la ligne ne peut pas supporter le montant, on annule tout
        if(canSoumettre):
            depense.statut="SOUMIS"
            depense.groupe_id=groupeValidateur.id
            depense.intervenant_ids="-"
            depense.agentAdministratif_id=utilisateur.id
            depense.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Engagement soumis '+\
            ' </font> par <font color="#256FBC">'+utilisateur.getNoms()+'</font>.<br/><br/>'+depense.trace
            for engagement in depense.engagement_collection:
                #recalcul des montant de l'engagment
                engagement.montant=DetailsDepense().SumParDepenseLigneBudget(engagement.Depense_id,engagement.LigneBudgetaire_id)
                #ligne budgetaire
                engagement.lignebudgetaire.cumulEngagement+=engagement.montant
                engagement.lignebudgetaire.creditRestant=engagement.lignebudgetaire.montantDefinitif-engagement.lignebudgetaire.cumulEngagement
                #engagement
                engagement.cumulEngagement=engagement.lignebudgetaire.cumulEngagement
                engagement.creditRestant=engagement.lignebudgetaire.creditRestant        
                
                db.session.add(engagement)
            create_validation(groupeValidateur,depense,"depense",utilisateur)
            db.session.add(depense)
            db.session.commit()
        else:
            return {"success":False,'message' :message}   
    else:
        return {"success":False,'message' : 'CET ENGAGEMENT EST DEJA SOUMIS OU VALIDE !'}        

    return {"success":True}

#permet d'enregistrer une imputation
def save_new_imputation(params):
    new_imputation=Imputation()
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("lastUserId")).first() 
    new_imputation=set_instance_attribut(params,new_imputation,True)
    new_imputation.statut="PROJET"
    new_imputation.dateEnregistrement=datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    new_imputation.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Ordonnancement '+\
    ' </font> enregistré par <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'
    
    save_changes(new_imputation)

    return {"success":True}

def save_update_imputation(params):
    l_imputation =db.session.query(Imputation).filter_by(id=params.get('id')).first()
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("lastUserId")).first()  
    workflowOrdonnancement=Parametre(code="P32").get_valeur().split("-")  
    if(l_imputation): # en cas de mise à jour
        #si l_imputation est en prevision ou rejetee on peut encore la modifier
        if(l_imputation.statut in ["PROJET","REJETE",'SOUMIS']):
            #si c'est l'utilisateur à la position actuelle du workflow il peux modifier
            if (workflowOrdonnancement and l_utilisateur.fonction):
                if(l_imputation.position in [i for i, val in enumerate(workflowOrdonnancement) if val == l_utilisateur.fonction.code] ):
                    Oldbanque_id=l_imputation.banque_id
                    exclusion=['fournisseur_id' ,'utilisateur_id','classe','lastUserId','nom','banque_id']           
                    l_imputation, les_modification=set_instance_attribut_updates(l_imputation,True,exclusion,params)   
                    #si la banque a changée on met à jour le numero ecriture
                    if(l_imputation.numeroEcriture):
                        if(Oldbanque_id!=l_imputation.banque_id):
                            new_banque=db.session.query(Banque).filter_by(id=l_imputation.banque_id).first()
                            numeroEcriture=l_imputation.numeroEcriture.split("/")
                            l_imputation.numeroEcriture=numeroEcriture[0]+"/"+numeroEcriture[1]+"/"+new_banque.code
                    l_imputation.trace+='<br/>- <b>Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b>'+\
                        ', <font color="red"> Ordonnancement </font></b> modifié par <font color="#256FBC">'+l_utilisateur.getNoms()+\
                        '</font>.<br/><u>Modifications Effectuées</u> :<br/>'+les_modification+'<br/><br/>'    
                    save_changes(l_imputation)
                else:
                    return {"success":False,'message' : 'CET ORDONNANCEMENT EST EN ATTENTE DE VALIDATION OU DEJA VALIDE ! SES INFORMATIONS NE PEUVENT PLUS ETRE MODIFIEES !'}
        else:
            return {"success":False,'message' : 'CET ORDONNANCEMENT EST EN ATTENTE DE VALIDATION OU DEJA VALIDE ! SES INFORMATIONS NE PEUVENT PLUS ETRE MODIFIEES !'}

    return {"success":True}

def  liberer_Ordonnancement(params):
    #informations du front
    utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("idUtilisateur")).first()
    for idc in params.get("ids").split(','):
        utilisateur.instanceOrdonnancement=utilisateur.instanceOrdonnancement.replace('-'+idc+'-', '-')
        
    db.session.add(utilisateur)
    try:
        db.session.commit()
    except Exception as e:
        return {"success":False}

    return jsonify({"success":True})

def  liberer_Engagement(params):
    #informations du front
    utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("idUtilisateur")).first()
    ordonnateur=db.session.query(Groupe).filter_by(code=Parametre(code="P22").get_valeur()).first()
    workflowEng=WorkflowEngagement()
    if utilisateur and ordonnateur:
        for idc in params.get("ids").split(','):
            utilisateur.instanceEngagement=utilisateur.instanceEngagement.replace('-'+idc+'-', '-')
            #si l'utilisateur est ordonnateur, et que l'estance a pour statut VALIDE, on avance le workflow
            if utilisateur in ordonnateur.utilisateur_collection:
                depense=db.session.query(Depense).filter_by(id=idc).first()
                if workflowEng and depense and depense.statut in ["VALIDE","REALISE"]:
                    if (depense.position+1<len(workflowEng.niveaux)):
                        depense.position=depense.position+1
                        db.session.add(depense)
            
        db.session.add(utilisateur)
    try:
        db.session.commit()
    except Exception as e:
        return {"success":False}

    return jsonify({"success":True})

#annuler une ordonnancement
def annuler_ordonnancement(params): 
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("utilisateurId")).first()
    imputation=db.session.query(Imputation).filter_by(id=params.get('imputation_id')).first()
    if(imputation):
        if(imputation.statut!="VALIDE"):
            imputation.annuler(l_utilisateur,params.get('observations'))
        else:
            return{"success":False,'message' : "Cet Ordonnancement est déjà Validé !"}       
    else:
        return {"success":False,'message' : "Une erreur est survenue lors de l'annulation !"} 
          
    return {"success":True}
#permet d'enregistrer une facture
def save_new_facture(params):
    """ print("eeeeeeeeeeeeeeeeeeeee")
    print(params) """
    new_facture=Facture()
    #imputation == ordonnancement
    l_imputation =db.session.query(Imputation).filter_by(id=params.get("imputation_id")).first()
    l_utilistateur=  db.session.query(Utilisateur).filter_by(id=params.get('utilisateurId')).first()
    wfOrdonnancement=WorkflowOrdonnancement()
    #si l'imputation est en prevision ou rejetee on peut encore la modifier
    if(l_imputation and l_utilistateur):
        if (l_imputation.statut in ["PROJET","REJETE",'COMPTA','ANNULE'] or \
            (l_imputation.statut=="SOUMIS" and l_imputation.position in wfOrdonnancement.PositionsUtilisateur(l_utilistateur))):
            new_facture=set_instance_attribut(params,new_facture,True)
            if(not new_facture.Existe()):
                if(not new_facture.PossedeOrdonnancementEncours()):
                    if(not new_facture.EstTotalementOrdonnance()):
                        new_facture.url=""
                        db.session.add(new_facture)
                        db.session.commit()
                        #calcul du taux de l'imputation
                        taux=new_facture.montant/new_facture.depense.montant
                        #application du taux aux engagement de la depense en lien avec la facture
                        for engagement in new_facture.depense.engagement_collection:
                            engagement.cumulImputation+=engagement.montant*taux
                        #mise à jour montant de l'imputation par le montant facture
                        montant=0
                        for facture in l_imputation.facture_collection:
                            montant+=facture.montant
                        
                        l_imputation.montant=montant
                        l_imputation.montantEnLettre=num2words(l_imputation.montant,lang="fr").capitalize()+" FCFA"
                        save_changes(l_imputation)
                    else:
                        return {"success":False,'message' : "ATTENTION L'ENGAGEMENT DE CETTE FACTURE EST DEJA SOLDE  !"}   
                else:
                    return {"success":False,'message' : "ATTENTION IL EXISTE DEJA UNE FACTURE DE CET ENGAGEMENT EN COURS D'ORDONNANCEMENT  !"}
            else:
                return {"success":False,'message' : 'ATTENTION CETTE FACTURE EXISTE DEJA POUR CET ORDONNANCEMENT !'}
        else:
            return {"success":False,'message' : 'CET ORDONNANCEMENT EST DEJA VALIDE OU SOUMIS ! SES INFORMATIONS NE PEUVENT PLUS ETRE MODIFIEES !'}
    else:
        return {"success":False,'message' : 'Attention ! Une erreur est survenue !'}    
    
    return {"success":True}

def save_update_facture(params):

    variationMontant=0
    wfOrdonnancement=WorkflowOrdonnancement()
    la_facture =db.session.query(Facture).filter_by(id=params.get('id')).first()
    l_utilistateur=  db.session.query(Utilisateur).filter_by(id=params.get('utilisateur_id')).first()    
    if(la_facture and l_utilistateur): # en cas de mise à jour
        #si l'imputation est en prevision ou rejetee on peut encore la modifier
        if(la_facture.imputation.statut in ["PROJET","REJETE",'COMPTA','ANNULE']) or \
            (la_facture.imputation.statut=="SOUMIS" and la_facture.imputation.position in wfOrdonnancement.PositionsUtilisateur(l_utilistateur)) :   
            if(not la_facture.PossedeOrdonnancementEncours()):
                if(not la_facture.EstTotalementOrdonnance()):        
                    OLD_facture= copy.deepcopy (la_facture)
                    la_facture=set_instance_attribut(params,la_facture,False)

                    if(float(la_facture.montant)!= OLD_facture.montant):               
                        variationMontant=float(la_facture.montant)-OLD_facture.montant
                        #mise à jour montant de l'imputation par la variable de la modification du montant facture
                        la_facture.imputation.montant+=variationMontant
                        la_facture.imputation.montantEnLettre=num2words(la_facture.imputation.montant,lang="fr").capitalize()+" FCFA"
                        #calcul du taux de l'imputation
                        taux=variationMontant/la_facture.depense.montant
                        #application du taux aux engagement de la depense en lien avec la facture
                        for engagement in la_facture.depense.engagement_collection:
                            engagement.cumulImputation+=engagement.montant*taux 

                    save_changes(la_facture)  
                else:
                    return {"success":False,'message' : "ATTENTION L'ENGAGEMENT DE CETTE FACTURE EST DEJA SOLDE  !"}   
            else:
                return {"success":False,'message' : "ATTENTION IL EXISTE DEJA UNE FACTURE DE CET ENGAGEMENT EN COURS D'ORDONNANCEMENT  !"}                 
        else:
            return {"success":False,'message' : "L'ORDONNANCEMENT DE CETTE FACTURE EST DEJA VALIDE OU SOUMIS ! SES INFORMATIONS NE PEUVENT PLUS ETRE MODIFIEES !"}
  
    return {"success":True} 

""" def save_update_facture(params):

    variationMontant=0
    la_facture =db.session.query(Facture).filter_by(id=params.get('id')).first()   
    if(la_facture): # en cas de mise à jour
        #si l'imputation est en prevision ou rejetee on peut encore la modifier
        if(la_facture.imputation.statut in ["PROJET","REJETE",'COMPTA']):   
            if(not la_facture.PossedeOrdonnancementEncours()):
                if(not la_facture.EstTotalementOrdonnance()):        
                    OLD_facture= copy.deepcopy (la_facture)
                    la_facture=set_instance_attribut(params,la_facture,False)
                    variationMontant=float(la_facture.montant)-OLD_facture.montant
                    #si l'imputation change
                    if (OLD_facture.imputation_id !=la_facture.imputation_id):   
                       #ancienne imputation 
                        OLD_facture.imputation.montant-=OLD_facture.montant
                        OLD_facture.imputation.montantEnLettre=num2words(OLD_facture.imputation.montant,lang="fr").capitalize()+" FCFA"  
                        print("sssssssssssssssss")
                        print(OLD_facture.imputation.libelle)
                        print(OLD_facture.imputation.id)
                        print(OLD_facture.imputation.montant)
                        save_changes(OLD_facture)
                        #nouvelle imputation
                        new_imputation =db.session.query(Imputation).filter_by(id=la_facture.imputation_id).first()
                        montant=0
                        for facture in new_imputation.facture_collection:
                            montant+=facture.montant   
                        new_imputation.montant=montant
                        new_imputation.montantEnLettre=num2words(new_imputation.montant,lang="fr").capitalize()+" FCFA"
                        print("aaaaaaaaaaaaaaaaaaa")
                        print(new_imputation.libelle)
                        print(new_imputation.id)
                        print(new_imputation.montant)
                        save_changes(new_imputation)
                    else:
                        if(variationMontant!= 0): 
                            #mise à jour montant de l'imputation par la variable de la modification du montant facture
                            la_facture.imputation.montant+=variationMontant
                            la_facture.imputation.montantEnLettre=num2words(la_facture.imputation.montant,lang="fr").capitalize()+" FCFA"
                    
                    #si la dépense change
                    if (OLD_facture.depense_id !=la_facture.depense_id):   
                        #pour les  engagements de l'ancienne dépense
                        taux=OLD_facture.montant/OLD_facture.depense.montant
                        #application du taux aux engagement de la depense en lien avec la facture
                        for engagement in OLD_facture.depense.engagement_collection:
                            engagement.cumulImputation-=engagement.montant*taux  
                        #pour les  engagements de la nouvelle dépense
                        save_changes(la_facture)
                        newtaux=la_facture.montant/la_facture.depense.montant
                        #application du taux aux engagement de la depense en lien avec la facture
                        for engagement in la_facture.depense.engagement_collection:
                            engagement.cumulImputation+=engagement.montant*newtaux
                        save_changes(OLD_facture)
                    else:
                        if(variationMontant!= 0): 
                            taux=variationMontant/la_facture.depense.montant
                            #application du taux aux engagement de la depense en lien avec la facture
                            for engagement in la_facture.depense.engagement_collection:
                                engagement.cumulImputation+=engagement.montant*taux 

                    save_changes(la_facture)  
                else:
                    return {"success":False,'message' : "ATTENTION L'ENGAGEMENT DE CETTE FACTURE EST DEJA SOLDE  !"}   
            else:
                return {"success":False,'message' : "ATTENTION IL EXISTE DEJA UNE FACTURE DE CET ENGAGEMENT EN COURS D'ORDONNANCEMENT  !"}                 
        else:
            return {"success":False,'message' : 'CET ORDONNANCEMENT EST DEJA VALIDE OU SOUMIS ! SES INFORMATIONS NE PEUVENT PLUS ETRE MODIFIEES !'}
  
    return {"success":True} """

#permet de supprimer une facture
def delete_facture(params):
    """ print("eeeeeeeeeeeeeeeeeeeee")
    print(params) """
    la_facture =db.session.query(Facture).filter_by(id=params.get('ids')).first()   
    if(la_facture): # en cas de mise à jour
        #si l'imputation est en prevision ou rejetee on peut encore la modifier
        if(la_facture.imputation.statut in ["PROJET","REJETE"]):           
            la_facture.imputation.montant-=la_facture.montant
            la_facture.imputation.montantEnLettre=num2words(la_facture.imputation.montant,lang="fr").capitalize()+" FCFA"
            #calcul du taux de l'imputation
            taux=la_facture.montant/la_facture.depense.montant
            #application du taux aux engagement de la depense en lien avec la facture
            for engagement in la_facture.depense.engagement_collection:
                engagement.cumulImputation-=engagement.montant*taux 
                
            db.session.query(Facture).filter_by(id=params.get('ids')).delete() 
            db.session.commit()
                              
        else:
            return {"success":False,'message' : 'CET ORDONNANCEMENT EST DEJA VALIDE OU SOUMIS ! SES INFORMATIONS NE PEUVENT PLUS ETRE MODIFIEES !'}
  
    return {"success":True}

#ajout pièce jointe comptable à l'imputation
def ajout_pieceComptable(params): 
    laDate=datetime.now()
    UPLOAD_FOLDER = Parametre(code="P24").get_valeur()+laDate.strftime('%Y%m%d')
    #recupération des information du front
    idUtilisateur=params.form.get("utilisateurId")
    imputationId=params.form.get("imputationId")
    depenseId=params.form.get("depenseId")
    #creation du repertoir si il n'existe pas
    try:
        if not os.path.isdir(UPLOAD_FOLDER):#création du repertoire de chargement des fichiers s'il n'existe pas
            os.mkdir(UPLOAD_FOLDER,0o777)
    except Exception as e:
        save_trace(idUtilisateur,f"Erreur création dossier pièce jointe <b>{str(e)}</b>", "CREATION DOSSIER")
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
                laPiece=PiecesJointe(dateAjout=datetime.now().strftime('%d/%m/%Y %H:%M:%S'),libelle=get_fichier_nom_ou_extension(nomFichier,0))
                laPiece.utilisateur_id=int(idUtilisateur)
                if(imputationId):
                    laPiece.imputation_id=int(imputationId)
                if(depenseId):
                    laPiece.depense_id=int(depenseId)
                laPiece.url=datetime.now().strftime('%Y%m%d/%H%M%S')+'U'+idUtilisateur+"_"+str(i)+get_fichier_nom_ou_extension(nomFichier,1)       
                save_changes(laPiece)
                destination_fichier=os.path.join(UPLOAD_FOLDER,laPiece.url.split('/')[1])
                file.save(destination_fichier) #copie du fichier vers la destination
                cpt+=1
            except Exception as ex:
                print(f"##################   Erreur base de données: {ex}")
                save_trace(params.form,f"Erreur de copie de la pièce jointe <b>{file.filename}</b>", "COPIE PIECEJOINTE")

    return {"success":True,"totalFichiers":str(len(les_fichiers)),"totalImportes":str(cpt)}

#associer courrier à une pièce jointe 
def associer_courrier_pieceComptable(params): 
    """ print("zzzzzzzzzzzzzzzzzzzzzzz")
    print(params) """

    laPiece=PiecesJointe(dateAjout=datetime.now().strftime('%d/%m/%Y %H:%M:%S'),url='')

    try:
        db.session.add(set_instance_attribut(params,laPiece,True))
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return {'success': False}

    
    return {"success":True}

#permet d'enregistrer un document de facture
def save_document_facture(params):
    facture=db.session.query(Facture).filter_by(id=params.form.get("id")).first()
    if (facture):
        repertoire_fichier=facture.url.split("/")
        UPLOAD_FOLDER = Parametre(code="P24").get_valeur()+repertoire_fichier[0]+"/"+repertoire_fichier[1]+"/"
        
        #recupération des information du front
        if 'fichiers[]' not in params.files: # on verifie si l'url contient des fichier et on les recupere
            return {"success":False}
        fichiers  = params.files.getlist('fichiers[]')
        try:
            if not os.path.isdir(UPLOAD_FOLDER):#création du repertoire de chargement des fichiers s'il n'existe pas
                os.makedirs(UPLOAD_FOLDER,0o777)
        except e:
            save_trace(params.form,f"Erreur création dossier Facture <b>{str(e)}</b>", "CREATION DOSSIER")
            return {"success":False}
        
        for file in fichiers: # pour chaque fichier on crée un document, on udpload le fichier puis on enrégistre le document
            if file:
                try:
                    
                    destination_fichier=os.path.join(UPLOAD_FOLDER, repertoire_fichier[2])
                    file.save(destination_fichier) #copie du fichier vers la destination
                except Exception as e:
                    save_trace(params.form,f"Erreur enregistrement facture <b>{str(e)}</b>", "ENREGISTREMENT FACTURE")
                    return {"success":False}
                
    return {"success":True}

#permet de vérifier s'il existe des lignes de plan d'action sans programme et des prévision sans activité
def check_infos_validation_budget(params):
    previsions=db.session.query(PrevisionBudgetaire) .filter(
        PrevisionBudgetaire.budget_id == params.get("budget_id"),
        PrevisionBudgetaire.activite_id.is_(None)).all()
    planactions=db.session.query(ExecutionPlanStrategique).filter(
        ExecutionPlanStrategique.budget_id == params.get("budget_id"),
        ExecutionPlanStrategique.programme_id.is_(None)).all()

    if(len(previsions)>0):
        return {"success":False,"message":"Attention! Il existe des prévisions budgétaires qui ne sont pas liées à une activité du plan d'action."}
    if(len(planactions)>0):
        return {"success":False,"message":"Attention! Il existe des activités du plan d'action qui ne sont pas liées à un programme."}
                
    return {"success":True}

#permet d'enregistrer la décision du budget
def save_decision(params):
    instance=None
    if params.form.get("classe")=="geb.Budget":
        instance=db.session.query(Budget).filter_by(id=params.form.get("id")).first()
    else:
        instance=db.session.query(VirementBudgetaire).filter_by(id=params.form.get("id")).first()
    if (instance):
       
        instance.statut=params.form.get("statut")
        repertoire_fichier=instance.url.split("/")
        UPLOAD_FOLDER = Parametre(code="P25").get_valeur()+repertoire_fichier[0]+"/"
      
        #recupération des information du front
        if 'fichiers[]' not in params.files: # on verifie si l'url contient des fichier et on les recupere
            return {"success":False}
        fichiers  = params.files.getlist('fichiers[]')
        try:
            if not os.path.isdir(UPLOAD_FOLDER):#création du repertoire de chargement des fichiers s'il n'existe pas
                os.makedirs(UPLOAD_FOLDER,0o777)
        except e:
            save_trace(1,f"Erreur création dossier budget <b>{str(e)}</b>", "CREATION DOSSIER")
            return {"success":False}
        
        for file in fichiers: # pour chaque fichier on crée un document, on udpload le fichier puis on enrégistre le document
            if file:
                try:
                    
                    destination_fichier=os.path.join(UPLOAD_FOLDER, instance.url.split('/')[1])
                    file.save(destination_fichier) #copie du fichier vers la destination
                except Exception as e:
                    print(str(e))
                    
                    save_trace(1,f"Erreur enregistrement decision budget <b>{str(e)}</b>", "ENREGISTREMENT DECISION BUDGET")
                    return {"success":False}
        save_changes(instance)
                
    return {"success":True}

#permet de soumettre une imputation
def soumettre_imputation(params):
    imputation=db.session.query(Imputation).filter_by(id=params.get('id')).first()
    if(imputation.canbeModified() and imputation.position==0):
        groupeValidateur=db.session.query(Groupe).filter_by(code=Parametre(code="P23").get_valeur()).first() 
        utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("utilisateurId")).first()
        if(utilisateur in groupeValidateur.utilisateur_collection) :
            imputation.statut="PROJET"
            imputation.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Ordonnancement soumis '+\
                ' </font> par <font color="#256FBC">'+utilisateur.getNoms()+'</font>.<br/><br/>'+imputation.trace
            imputation.groupe_id=groupeValidateur.id
            imputation.intervenant_ids="-"
            create_validation(groupeValidateur,imputation,"imputation",utilisateur)
            save_changes(imputation) 
        else:
            return {"success":False,'message' : "Attention! Vous ne faite pas partie du workflow d'ordonnancement !"}  
    else:
        return {"success":False,'message' : 'CET ORDONNANCEMENT EST DEJA SOUMIS OU VALIDE !'}        

    return {"success":True}


#permet d'enregistrer un collectif budgetaire 
""" def save_new_collectif_budgetaire(params):
    new_collectif = CollectifBudgetaire()
    new_collectif2 = CollectifBudgetaire()
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("utilisateur_id")).first()  
    la_ligneDepart=db.session.query(LigneBudgetaire).filter_by(id=params.get('ligneBudgetaire_id1')).first()
    la_ligneArrivee=db.session.query(LigneBudgetaire).filter_by(id=params.get('ligneBudgetaire_id2')).first()
    new_collectif.id=None
    new_collectif2.id=None
    new_collectif.libelle=params.get("libelle")
    new_collectif2.libelle=params.get("libelle")

    if(int(params.get("permutation"))==0):
        #ne pas permettre si la ligne possede deja un collectif qui n'est pas validé
        if(not la_ligneDepart.cheick_collectif_non_valide()):
            
            #determination du sens des collectifs
            if(params.get("sens")=="DEBIT"):                       
                new_collectif.sens="DEBIT"
                new_collectif2.sens="CREDIT"
            else:
                new_collectif.sens="CREDIT"
                new_collectif2.sens="DEBIT"

            #si le nouveau montant est inférieur au montant définitif et  inférieur au cumul des engagement sur la ligne depart, ne pas permettre
            if(not la_ligneDepart.cheick_disponibilite(float(params.get('collectif')),new_collectif.sens) or
                not la_ligneArrivee.cheick_disponibilite(float(params.get('collectif')),new_collectif2.sens)):
                return {"success":False,'message' : 'LE CREDIT DISPONIBLE NE PERMET PAS CETTE ACTION !'}
            
            action="par transfert en "+params.get("sens")+" du compte "+la_ligneDepart.comptebudgetaire.code+" vers le compte "+la_ligneArrivee.comptebudgetaire.code
            #collectif de la ligne depart
            new_collectif.collectif=params.get("collectif")
            new_collectif.setMontantFinal(la_ligneDepart.montantDefinitif) #obtenu à partir du sens et du collectif
            new_collectif.montantInitial=la_ligneDepart.montantDefinitif
            new_collectif=set_infos_collectif(new_collectif,params.get("ligneBudgetaire_id1"),l_utilisateur,action)
            
            #collectif de la ligne arrivee
            new_collectif2.collectif=params.get("collectif")
            new_collectif2.setMontantFinal(la_ligneArrivee.montantDefinitif)
            new_collectif2.montantInitial=la_ligneArrivee.montantDefinitif
            new_collectif2=set_infos_collectif(new_collectif2,params.get("ligneBudgetaire_id2"),l_utilisateur,action)

        else:
            return {"success":False,'message' : "LA LIGNE BUDGETAIRE (" +la_ligneDepart.comptebudgetaire.code+") DISPOSE D'UN PROJET DE COLLECTIF NON ENCORE VALIDE!"}
    else:
        
        if(not la_ligneDepart.cheick_collectif_non_valide()):
            if(not la_ligneArrivee.cheick_collectif_non_valide()):
                #si le nouveau montant est inférieur au montant définitif et  inférieur au cumul des engagement sur la ligne, ne pas permettre
                montantcollectif=la_ligneArrivee.montantDefinitif-la_ligneDepart.montantDefinitif
                if(not la_ligneArrivee.cheick_disponibilite_permutation(la_ligneDepart.montantDefinitif)or
                not la_ligneDepart.cheick_disponibilite_permutation(la_ligneArrivee.montantDefinitif)):
                    return {"success":False,'message' : "CETTE PERMUTATION N'EST PAS POSSIBLE CAR LES CREDITS DISPONIBLES SONT INSSUFISANTS !"}
                
                action="par permutation des lignes "+la_ligneDepart.comptebudgetaire.code+" et "+la_ligneArrivee.comptebudgetaire.code
                #collectif de la ligne depart
                new_collectif.montantFinal=la_ligneArrivee.montantDefinitif
                new_collectif.montantInitial=la_ligneDepart.montantDefinitif
                #determination du sens des collectifs
                if(montantcollectif<0):                       
                    new_collectif.sens="DEBIT"
                    new_collectif2.sens="CREDIT"
                else:
                    new_collectif.sens="CREDIT"
                    new_collectif2.sens="DEBIT"
                new_collectif.collectif=abs(montantcollectif)

                new_collectif=set_infos_collectif(new_collectif,params.get("ligneBudgetaire_id1"),l_utilisateur,action)
                #collectif de la ligne arrivee
                new_collectif2.collectif=abs(montantcollectif)
                new_collectif2.montantFinal=la_ligneDepart.montantDefinitif
                new_collectif2.montantInitial=la_ligneArrivee.montantDefinitif
                new_collectif2=set_infos_collectif(new_collectif2,params.get("ligneBudgetaire_id2"),l_utilisateur,action)

            else:
                return {"success":False,'message' : "LA LIGNE BUDGETAIRE (" +la_ligneArrivee.comptebudgetaire.code+") DISPOSE D'UN PROJET DE COLLECTIF NON ENCORE VALIDE!"}
        else:
            return {"success":False,'message' : "LA LIGNE BUDGETAIRE (" +la_ligneDepart.comptebudgetaire.code+") DISPOSE D'UN PROJET DE COLLECTIF NON ENCORE VALIDE!"}
    
    db.session.add(new_collectif)
    db.session.add(new_collectif2)
    db.session.commit()
    new_collectif.collectifBudgetaire2_id=new_collectif2.id
    new_collectif2.collectifBudgetaire2_id=new_collectif.id
    save_changes(new_collectif)
    save_changes(new_collectif2)

    return {"success":True} """
def save_new_collectif_budgetaire(params):
    """ print("eeeeeeeeeeeeeeeeee")
    print(params) """

    new_collectif = CollectifBudgetaire()
    new_collectif2 = CollectifBudgetaire()
    new_virement=VirementBudgetaire()
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("utilisateur_id")).first()  
    la_ligneDepart=db.session.query(LigneBudgetaire).filter_by(id=params.get('ligneBudgetaire_id1')).first()
    la_ligneArrivee=db.session.query(LigneBudgetaire).filter_by(id=params.get('ligneBudgetaire_id2')).first()
    new_collectif.id=None
    new_collectif2.id=None
    new_collectif.libelle=params.get("libelle")
    new_collectif2.libelle=params.get("libelle")
    if(la_ligneDepart and la_ligneArrivee and l_utilisateur):
        #ne pas permettre si la ligne possede deja un collectif qui n'est pas validé
        if(not la_ligneDepart.cheick_collectif_non_valide()):
            #determination du sens des collectifs
            if(params.get("sens")=="DEBIT"):                       
                new_collectif.sens="DEBIT"
                new_collectif2.sens="CREDIT"
            else:
                new_collectif.sens="CREDIT"
                new_collectif2.sens="DEBIT"

            #si le nouveau montant est inférieur au montant définitif et  inférieur au cumul des engagement sur la ligne depart, ne pas permettre
            if(not la_ligneDepart.cheick_disponibilite(float(params.get('collectif')),new_collectif.sens) or
                not la_ligneArrivee.cheick_disponibilite(float(params.get('collectif')),new_collectif2.sens)):
                return {"success":False,'message' : 'LE CREDIT DISPONIBLE NE PERMET PAS CETTE ACTION !'}
            
            action="par transfert en "+params.get("sens")+" du compte "+la_ligneDepart.comptebudgetaire.code+" vers le compte "+la_ligneArrivee.comptebudgetaire.code
            #virement
            new_virement.libelle=params.get("libelle")
            new_virement.ligneBudgetaireDepart_id=la_ligneDepart.id
            new_virement.ligneBudgetaireArrivee_id=la_ligneArrivee.id
            new_virement.collectif=params.get("collectif")
            new_virement.budget_id=params.get("budgetId")
            new_virement.statut="PROJET"
            new_virement.url=datetime.now().strftime('%Y%m%d/%H%M%S')+'U'+params.get("utilisateur_id")+".pdf"
            new_virement.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Projet de Virement Créé  </font> par <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'
            db.session.add(new_virement)
            db.session.commit()
            #collectif de la ligne depart
            new_collectif.virementBudgetaire_id=new_virement.id
            new_collectif.collectif=params.get("collectif")
            new_collectif.setMontantFinal(la_ligneDepart.montantDefinitif) #obtenu à partir du sens et du collectif
            new_collectif.montantInitial=la_ligneDepart.montantDefinitif
            new_collectif=set_infos_collectif(new_collectif,params.get("ligneBudgetaire_id1"),l_utilisateur,action)
            
            #collectif de la ligne arrivee
            new_collectif2.virementBudgetaire_id=new_virement.id
            new_collectif2.collectif=params.get("collectif")
            new_collectif2.setMontantFinal(la_ligneArrivee.montantDefinitif)
            new_collectif2.montantInitial=la_ligneArrivee.montantDefinitif
            new_collectif2=set_infos_collectif(new_collectif2,params.get("ligneBudgetaire_id2"),l_utilisateur,action)

        else:
            return {"success":False,'message' : "LA LIGNE BUDGETAIRE (" +la_ligneDepart.comptebudgetaire.code+") DISPOSE D'UN PROJET DE COLLECTIF NON ENCORE VALIDE!"}

        db.session.add(new_collectif)
        db.session.add(new_collectif2)
        db.session.commit()
        new_collectif.collectifBudgetaire2_id=new_collectif2.id
        new_collectif2.collectifBudgetaire2_id=new_collectif.id
        save_changes(new_collectif)
        save_changes(new_collectif2)

    return {"success":True}

def save_update_collectif_budgetaire(params):
    """ print("eeeeeeeeeeeeeeeeee")
    print(params) """
    le_virement =db.session.query(VirementBudgetaire).filter_by(id=params.get('id')).first()
    if le_virement:
        le_virement.libelle=params.get('libelle')
        le_virement.collectif=params.get("collectif")
        collectif_1 =db.session.query(CollectifBudgetaire).filter_by(virementBudgetaire_id=le_virement.id).first()
        l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("utilisateur_id")).first()  
        
        if(collectif_1 and collectif_1.collectifbudgetaire): # en cas de mise à jour, collectif_1.collectifbudgetaire= deuxième collectif  
            if(collectif_1.canbeModified()):
                sensCollectif2="CREDIT"
                if(params.get('sens')=="CREDIT"):
                    sensCollectif2="DEBIT"
                if(not collectif_1.lignebudgetaire.cheick_disponibilite(float(params.get('collectif')),params.get('sens'))or
                not collectif_1.collectifbudgetaire.lignebudgetaire.cheick_disponibilite(float(params.get('collectif')),sensCollectif2)):
                    return {"success":False,'message' : 'LE CREDIT DISPONIBLE NE PERMET PAS CETTE ACTION !'}        
            
                #collectif 1
                collectif_1.trace+='<br/>- <b>Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b>'+\
                    ', <font color="red"> Collectif Budgétaire </font></b> modifié par <font color="#256FBC">'+l_utilisateur.getNoms()+\
                    '</font>.<br/><u>Modifications Effectuées</u> :<br/>'+collectif_1.get_modification(params.get('libelle'),float(params.get('collectif')))+'<br/><br/>'
                collectif_1.libelle=params.get('libelle')
                collectif_1.collectif=float(params.get('collectif'))
                collectif_1.setMontantFinal(collectif_1.lignebudgetaire.montantDefinitif)
                collectif_1.montantInitial=collectif_1.lignebudgetaire.montantDefinitif
                #collectif 2
                collectif_1.collectifbudgetaire.trace+='<br/>- <b>Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b>'+\
                    ', <font color="red"> Collectif Budgétaire </font></b> modifié par <font color="#256FBC">'+l_utilisateur.getNoms()+\
                    '</font>.<br/><u>Modifications Effectuées</u> :<br/>'+collectif_1.collectifbudgetaire.get_modification(params.get('libelle'),float(params.get('collectif')))+'<br/><br/>'
                collectif_1.collectifbudgetaire.libelle=params.get('libelle')
                collectif_1.collectifbudgetaire.collectif=float(params.get('collectif'))
                collectif_1.collectifbudgetaire.setMontantFinal(collectif_1.collectifbudgetaire.lignebudgetaire.montantDefinitif)
                collectif_1.collectifbudgetaire.montantInitial=collectif_1.collectifbudgetaire.lignebudgetaire.montantDefinitif
                save_changes(le_virement)
                save_changes(collectif_1)
            else:
                return {"success":False,'message' : 'CE COLLECTIF NE PEUT PAS ETRE MODIFIE CAR IL EST DEJA VALIDE OU EN COURS DE VALIDATION!'}     
        

    return {"success":True}

#permet de soumettre un virement budgetaire
def soumettre_collectif(params):
    """ print("eeeeeeeeeeeeeeeeee")
    print(params) """
    le_virement =db.session.query(VirementBudgetaire).filter_by(id=params.get('id')).first()
    if le_virement:
        collectif=db.session.query(CollectifBudgetaire).filter_by(virementBudgetaire_id=le_virement.id).first()

        if(collectif and collectif.lignebudgetaire.budget.statut not in ["PROJET","CLOTURE"]):
            
            if(le_virement.canbeModified()):
                l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("utilisateurId")).first()
                groupeValidateur=db.session.query(Groupe).filter_by(code=Parametre(code="P20").get_valeur()).first()     
                if(groupeValidateur):
                    le_virement.groupe_id=groupeValidateur.id
                    le_virement.intervenant_ids="-"
                    le_virement.statut="SOUMIS"
                    le_virement.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Projet de Virement Budgétaire soumis pour validation'+\
                        ' </font> par <font color="#256FBC">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'
                    collectif.statut="SOUMIS"
                    collectif.collectifbudgetaire.statut="SOUMIS"
                    
                    """ if(collectif.permutation==1):
                        #si le nouveau montant est inférieur au montant définitif et  inférieur au cumul des engagement sur la ligne, ne pas permettre
                        if(not collectif.collectifbudgetaire.lignebudgetaire.cheick_disponibilite_permutation(collectif.lignebudgetaire.montantDefinitif)or
                        not collectif.lignebudgetaire.cheick_disponibilite_permutation(collectif.collectifbudgetaire.lignebudgetaire.montantDefinitif)):
                            return {"success":False,'message' : "CETTE PERMUTATION N'EST PAS POSSIBLE CAR LES CREDITS DISPONIBLES SONT INSSUFISANTS !"}

                        montantCollectif=abs(collectif.collectifbudgetaire.lignebudgetaire.montantDefinitif-collectif.lignebudgetaire.montantDefinitif)               
                        #collectif de la ligne depart
                        collectif.montantFinal=collectif.collectifbudgetaire.lignebudgetaire.montantDefinitif
                        collectif.montantInitial=collectif.lignebudgetaire.montantDefinitif
                        collectif.collectif=montantCollectif
                        #collectif de la ligne arrivee
                        collectif.collectifbudgetaire.montantFinal=collectif.lignebudgetaire.montantDefinitif
                        collectif.collectifbudgetaire.montantInitial=collectif.collectifbudgetaire.lignebudgetaire.montantDefinitif
                        collectif.collectifbudgetaire.collectif=montantCollectif
                                    
                    else: """
                        #on vérifie toujours s'il ya disponibilité sur la ligne
                    if(not collectif.lignebudgetaire.cheick_disponibilite(collectif.collectif,collectif.sens)):
                        return {"success":False,'message' : 'LE CREDIT DISPONIBLE NE PERMET PAS CETTE ACTION !'}
                
                    #collectif de la ligne depart
                    collectif.setMontantFinal(collectif.lignebudgetaire.montantDefinitif)
                    collectif.montantInitial=collectif.lignebudgetaire.montantDefinitif
                    #collectif de la ligne arrivee
                    collectif.collectifbudgetaire.setMontantFinal(collectif.collectifbudgetaire.lignebudgetaire.montantDefinitif)
                    collectif.collectifbudgetaire.montantInitial=collectif.collectifbudgetaire.lignebudgetaire.montantDefinitif
                    #fin if(collectif.permutation==1)
        
                    #lignes budgetaires
                    collectif.lignebudgetaire.montantDefinitif=collectif.montantFinal
                    collectif.collectifbudgetaire.lignebudgetaire.montantDefinitif=collectif.collectifbudgetaire.montantFinal
                    save_changes(le_virement)
                    save_changes(collectif)
                    #création des validations
                    create_validation(groupeValidateur,le_virement,"virement",l_utilisateur)

                else:
                    return {"success":False,'message' : "Veuillez contacter l'administrateur pour parametrer les validateurs !"}
            else:
                return {"success":False,'message' : 'CE COLLECTIF EST DEJA SOUMIS OU VALIDE !'} 
        else:
                return {"success":False,'message' : 'VOUS NE POUVEZ PAS FAIRE DE COLLECTIF CAR LE BUDGET EST EN PROJET OU DEJA CLOTURE !'} 
            
    return {"success":True}


#permet de créer des validation
def create_validation(groupeValidateur,instance,typeInstance,l_utilisateur):
    if(typeInstance=="depense"): #pour dépense,
        workflowEngagement=Parametre(code="P33").get_valeur().split("-")
        ordonnateur=db.session.query(Groupe).filter_by(code=Parametre(code="P22").get_valeur()).first()
        if workflowEngagement:
            #création des validations,  si l'utilisateur n'est ordonnateur et la depense ne possède pas de bon de commande, on ne crée pas de validation pour lui
            for utilisateur in groupeValidateur.utilisateur_collection:
                if(not (utilisateur in ordonnateur.utilisateur_collection and instance.possedeBonDeCommande==0 )):
                    validation=Validation()
                    #on vérifie si la validation pour cet utilisateur existe
                    if(l_utilisateur in groupeValidateur.utilisateur_collection and l_utilisateur.id==utilisateur.id):
                        validation.dateAction=datetime.now().strftime('%d/%m/%Y %H:%M:%S')
                        validation.action="VISE"
                    validation.depense_id=instance.id
                    validation.utilisateur_id =utilisateur.id
                    db.session.add(validation)
             
            #transfert de l'instance
            #si l'utilisateur qui crée la validation est un validateur, on transfert l'engagment à l'utilisateur n+1
            if(l_utilisateur in groupeValidateur.utilisateur_collection):
                positionActuelleUserN1=workflowEngagement.index(l_utilisateur.fonction.code)+1
                if (positionActuelleUserN1<len(workflowEngagement)):
                    #on récupère l'utilisateur qui est à la position n+1 du workflow ET on lui assigne l'instance
                    for utilisateurN1 in groupeValidateur.utilisateur_collection:
                        if(utilisateurN1.fonction.code==workflowEngagement[positionActuelleUserN1]):
                            if('-'+str(instance.id)+'-' not in  utilisateurN1.instanceEngagement):
                                utilisateurN1.instanceEngagement+=str(instance.id)+"-"
                                instance.position=positionActuelleUserN1
                                instance.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b> Projet d\'engagement transféré à '+\
                                ' <font color="#256FBC">'+utilisateurN1.getNoms()+'</font> par <font color="red">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'
                                db.session.add(utilisateurN1)
                else:
                    if('-'+str(instance.id)+'-' not in  l_utilisateur.instanceEngagement):
                        l_utilisateur.instanceEngagement+=str(instance.id)+"-"
                        instance.position=workflowEngagement.index(l_utilisateur.fonction.code)
                        instance.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b> Projet d\'engagement transféré à '+\
                            ' <font color="#256FBC">'+l_utilisateur.getNoms()+'</font> par <font color="red">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'
                        db.session.add(l_utilisateur)
            else:#on transfert à l'utilisateur à la postion 0 du workflow
                for utilisateur in groupeValidateur.utilisateur_collection:      
                    if(utilisateur.fonction.code==workflowEngagement[0]):
                        if('-'+str(instance.id)+'-' not in  utilisateur.instanceEngagement):
                            utilisateur.instanceEngagement+=str(instance.id)+"-"
                            instance.position=workflowEngagement.index(utilisateur.fonction.code)
                            instance.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b> Projet d\'engagement transféré à '+\
                                ' <font color="#256FBC">'+utilisateur.getNoms()+'</font> par <font color="red">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'
                            db.session.add(utilisateur)

    elif (typeInstance=="virement"):
        for utilisateur in groupeValidateur.utilisateur_collection:
            validation=Validation()
            validation.virementBudgetaire_id=instance.id
            validation.utilisateur_id =utilisateur.id
            db.session.add(validation)
    else:
        workflowOrdonnancement=Parametre(code="P32").get_valeur().split("-")
        if workflowOrdonnancement: 
            #création des validations
            for utilisateur in groupeValidateur.utilisateur_collection:
                validation=Validation()
                if(l_utilisateur in groupeValidateur.utilisateur_collection and l_utilisateur.id==utilisateur.id):
                    validation.dateAction=datetime.now().strftime('%d/%m/%Y %H:%M:%S')
                    validation.action="VISE"
                validation.imputation_id=instance.id
                validation.utilisateur_id =utilisateur.id
                db.session.add(validation)
            #transfert de l'instance
            #si l'utilisateur qui crée la validation est un validateur, 
            if(l_utilisateur in groupeValidateur.utilisateur_collection):
                positionActuelleUserN1=workflowOrdonnancement.index(l_utilisateur.fonction.code)+1
                if (positionActuelleUserN1<len(workflowOrdonnancement)):
                    #on récupère l'utilisateur qui est à la position n+1 du workflow
                    for utilisateurN1 in groupeValidateur.utilisateur_collection:
                        if(utilisateurN1.fonction.code==workflowOrdonnancement[positionActuelleUserN1]):
                            if('-'+str(instance.id)+'-' not in  utilisateurN1.instanceOrdonnancement):
                                utilisateurN1.instanceOrdonnancement+=str(instance.id)+"-"
                                instance.position=positionActuelleUserN1
                                instance.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b> Projet d\'ordonnancement transféré à '+\
                                ' <font color="#256FBC">'+utilisateurN1.getNoms()+'</font> par <font color="red">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'
                                db.session.add(utilisateurN1)
            else:#on transfert à l'utilisateur à la postion 0 du workflow
                if(utilisateur.fonction.code==workflowOrdonnancement[0]):
                    if('-'+str(instance.id)+'-' not in  utilisateur.instanceOrdonnancement):
                        utilisateur.instanceOrdonnancement+=str(instance.id)+"-"
                        instance.position=workflowEngagement.index(utilisateur.fonction.code)
                        instance.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b> Projet d\'ordonnancement transféré à '+\
                                ' <font color="#256FBC">'+utilisateur.getNoms()+'</font> par <font color="red">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'
                        db.session.add(utilisateur)

      

    db.session.commit()
    
#permet d'effectuer une validation de collectif budgetaire, d'imputation ou de la depense
def faire_validation(params):
    ordonnateur=db.session.query(Groupe).filter_by(code=Parametre(code="P22").get_valeur()).first()
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("idUtilisateur")).first()
    la_validation=None
    l_instance=None 
    if(params.get("classe")=="geb.Depense"):
        la_validation=db.session.query(Validation).filter_by(depense_id=params.get("id"),utilisateur_id=l_utilisateur.id).order_by(Validation.id.desc()).first()
        if(la_validation):
            l_instance =db.session.query(Depense).filter_by(id=la_validation.depense_id).first()
       
    elif(params.get("classe")=="geb.VirementBudgetaire"):
        la_validation=db.session.query(Validation).filter_by(virementBudgetaire_id=params.get("id"),utilisateur_id=l_utilisateur.id).order_by(Validation.id.desc()).first()
        if(la_validation):
            l_instance =db.session.query(VirementBudgetaire).filter_by(id=la_validation.virementBudgetaire_id).first()
    else:
        la_validation=db.session.query(Validation).filter_by(imputation_id=params.get("id"),utilisateur_id=l_utilisateur.id).order_by(Validation.id.desc()).first()
        if(la_validation):
            l_instance =db.session.query(Imputation).filter_by(id=la_validation.imputation_id).first()
        

    if(la_validation and l_instance):
        #la_validation=set_instance_attribut(params,la_validation,False)#recuperation des informations du front
        la_validation.action=params.get("action_")
        la_validation.dateAction=datetime.now().strftime('%d/%m/%Y %H:%M:%S')
       
        #ajout de l'id de l'intervenant a l'instance
        if('-'+params.get("idUtilisateur")+'-' not in l_instance.intervenant_ids):
            l_instance.intervenant_ids+=params.get("idUtilisateur")+"-"
        #si c'est une imputation (ordonnancement) on recupere le comptable, le chef comptable et le l'ordonnateur
        if(params.get("classe")=="geb.Imputation"):
            codeComptable=Parametre(code="P26").get_valeur()
            codeChefComptable=Parametre(code="P27").get_valeur()
            l_instance.statut="SOUMIS"
            workflow=WorkflowOrdonnancement()
            if(l_utilisateur.fonction and l_utilisateur.fonction.code==codeComptable):
                l_instance.comptable_id=l_utilisateur.id
            if(l_utilisateur.fonction and l_utilisateur.fonction.code==codeChefComptable):
                l_instance.chefComptable_id=l_utilisateur.id
            if(la_validation.action=="REJETE"):
                workflow.ReculerWorkFlow(l_utilisateur,l_instance,params.get("motifStatut"))
            elif(la_validation.action=="VALIDE"):
                workflow.AvancerWorkFlow(l_utilisateur,l_instance)
            

        #si c'est une dépense, recuperer l'agent administratif, et le csap, ce dernier peut faire la validation si la depense ne possède pas de bon de commande
        if(params.get("classe")=="geb.Depense"):
            workflowEng=WorkflowEngagement()
            codeAgentAdmin=Parametre(code="P28").get_valeur()
            codeCSAP=Parametre(code="P29").get_valeur()
           
            if(l_utilisateur.fonction and (l_utilisateur.fonction.code==codeAgentAdmin or l_utilisateur.fonction.code==codeCSAP)):
                if(l_utilisateur.fonction.code==codeAgentAdmin):
                    l_instance.agentAdministratif_id =l_utilisateur.id
                if(l_utilisateur.fonction.code==codeCSAP):#pour le CSAP
                    l_instance.csap_id =l_utilisateur.id
                    if(not l_instance.possedeBonDeCommande):
                        if(la_validation.action=="REJETE"):
                            l_instance.rejeterPropostionValidation(l_utilisateur)
                        elif(la_validation.action=="VALIDE"):
                            l_instance.accepterPropostionValidation(l_utilisateur)
                            workflowEng.EnvoyerInstanceLastWorkFlow(l_utilisateur,l_instance)

                if(la_validation.action=="VALIDE" ):
                    la_validation.action="VISE"
            #workflow
            if(la_validation.action=="REJETE"):
                workflowEng.ReculerWorkFlow(l_utilisateur,l_instance,params.get("motifStatut"))
            elif(la_validation.action in ["VALIDE","VISE"]):
                workflowEng.AvancerWorkFlow(l_utilisateur,l_instance)
        # rejet ou validation final si c'est l'ordonnateur
        if(l_utilisateur in ordonnateur.utilisateur_collection):
            if(la_validation.action=="REJETE"):
                l_instance.se_id=None
                l_instance.rejeterPropostionValidation(l_utilisateur)
            elif(la_validation.action=="VALIDE"):
                l_instance.se_id=l_utilisateur.id
                l_instance.accepterPropostionValidation(l_utilisateur)
            


        save_changes(la_validation)
          

    return {"success":True}


def get_MesStats_budget(params):
    """ textCollectif="SELECT c.* FROM \
        geb_collectif_budgetaire c LEFT JOIN generic_groupe g ON c.groupe_id=g.id\
        INNER JOIN generic_groupe_utilisateurs gu ON g.id=gu.Groupe_id \
        INNER JOIN generic_utilisateur u ON gu.Utilisateur_id=u.id WHERE c.statut='SOUMIS' AND u.id="+params.get("idUtilisateur")  """
    utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("idUtilisateur")).first()
    idsOrdonnancement=(utilisateur.instanceOrdonnancement.replace("-",",")[1:])[:-1]
    idsEngagement=(utilisateur.instanceEngagement.replace("-",",")[1:])[:-1]
    if(idsOrdonnancement==''):
        idsOrdonnancement='0'
    if(idsEngagement==''):
        idsEngagement='0'
    
    textVirement="SELECT v.* FROM \
        geb_virement_budgetaire v LEFT JOIN generic_groupe g ON v.groupe_id=g.id\
        INNER JOIN generic_groupe_utilisateurs gu ON g.id=gu.Groupe_id \
        INNER JOIN generic_utilisateur u ON gu.Utilisateur_id=u.id WHERE v.statut='SOUMIS' AND u.id="+params.get("idUtilisateur")+" and budget_id="+ params.get("budget_id")
    
    """  textDepense="SELECT d.* FROM \
        geb_depense d LEFT JOIN generic_groupe g ON d.groupe_id=g.id\
        INNER JOIN generic_groupe_utilisateurs gu ON g.id=gu.Groupe_id \
        INNER JOIN generic_utilisateur u ON gu.Utilisateur_id=u.id WHERE d.statut='SOUMIS' AND u.id="+params.get("idUtilisateur")+" and budget_id="+ params.get("budget_id") """
    
    textDepense="SELECT id FROM geb_depense  WHERE id IN ("+idsEngagement+") and budget_id="+ params.get("budget_id")
    textImputation="SELECT id FROM geb_imputation  WHERE id IN ("+idsOrdonnancement+") and budget_id="+ params.get("budget_id")
  
   
    reponse={}
    reponse["success "]=True
    if(utilisateur):
        """ reponse["totalMesCollectifsBudgetairesAvalider"]=len(db.session.query(CollectifBudgetaire).from_statement(text(textCollectif)).all())  """
        reponse["totalMesVirementsAvalider"]=len(db.session.query(VirementBudgetaire).from_statement(text(textVirement)).all())
        reponse["totalMesDepensesAvalider"]=len(db.session.query(Depense).from_statement(text(textDepense)).all())
        """ reponse["totalMesImputationsAvalider"]=len(db.session.query(Depense).from_statement(text(textImputation)).all()) """
        reponse["totalMesImputationsAvalider"]=len(db.session.query(Imputation).from_statement(text(textImputation)).all())
        reponse["totalMesCourrierArrivees"]=len(utilisateur.instanceCourrierArrivee.split('-'))-2   
     
    return reponse

def get_MesCollectifsBudgetairesAvalider(params):
    textCollectif="SELECT c.*,l.code FROM \
        geb_collectif_budgetaire c INNER JOIN geb_ligne_budgetaire l ON c.ligneBudgetaire_id=l.id LEFT JOIN generic_groupe g ON c.groupe_id=g.id\
        INNER JOIN generic_groupe_utilisateurs gu ON g.id=gu.Groupe_id \
        INNER JOIN generic_utilisateur u ON gu.Utilisateur_id=u.id WHERE c.statut='SOUMIS' AND u.id=:id"
    
    """ collectifs=db.session.query(CollectifBudgetaire).from_statement(text(textCollectif))
    collectifSchema=GenericSchema(CollectifBudgetaire).add_schema().Schema(many=True) """

    results=[dict(ligne) for ligne in db.session.execute(text(textCollectif),{"id":params.get("idUtilisateur")})]

    #return jsonify({"success":True,"data":collectifSchema.dump(collectifs)})

    return jsonify({"success":True,"data":results})

# determine chez qui se trouve un courrier
def  getInstanceChezQui(params):
    #informations du front
    classe=params.get("classe")
    user=None
    instance=None
    if(classe=="Engagement"):
        instance=db.session.query(Depense).filter_by(id=params.get("id")).first()
        user=db.session.query(Utilisateur).from_statement(text("SELECT * FROM \
        generic_utilisateur WHERE instanceEngagement LIKE '%-"+params.get("id")+"-%'" )).first()
    elif(classe=="Ordonnancement"):
        instance=db.session.query(Imputation).filter_by(id=params.get("id")).first()
        user=db.session.query(Utilisateur).from_statement(text("SELECT * FROM \
        generic_utilisateur WHERE instanceOrdonnancement LIKE '%-"+params.get("id")+"-%'" )).first()
    if instance and (user and user.fonction):
        return jsonify({"success":True,"code":user.fonction.code,"statut":instance.statut})


    return jsonify({"success":False})

def get_MesDepensesAvalider(params):
 
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("idUtilisateur")).first()
    idsEngagement=(l_utilisateur.instanceEngagement.replace("-",",")[1:])[:-1]
    if(idsEngagement==''):
        idsEngagement='0'
    requette="SELECT * FROM geb_depense  WHERE id IN ("+idsEngagement+") and budget_id=:budget_id"
    db.session.expire_all()
    db.session.remove()
    results=[dict(ligne) for ligne in db.session.execute(text(requette),{"budget_id":params.get("budget_id")})]

    return jsonify({"success":True,"data":results})

def get_MesImputationsAvalider(params):
    """ textImputation="SELECT d.* FROM \
        geb_imputation d LEFT JOIN generic_groupe g ON d.groupe_id=g.id\
        INNER JOIN generic_groupe_utilisateurs gu ON g.id=gu.Groupe_id \
        INNER JOIN generic_utilisateur u ON gu.Utilisateur_id=u.id WHERE d.statut='SOUMIS' AND u.id="+params.get("idUtilisateur") """
    
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("idUtilisateur")).first()
    idsOrdonnancement=(l_utilisateur.instanceOrdonnancement.replace("-",",")[1:])[:-1]
    if(idsOrdonnancement==''):
        idsOrdonnancement='0'
    requette="SELECT i.*,f.nom FROM geb_imputation i LEFT JOIN geb_fournisseur f ON i.fournisseur_id=f.id  WHERE i.id IN ("+idsOrdonnancement+") and budget_id=:budget_id ORDER BY id DESC"
    db.session.expire_all()
    db.session.remove()
    results=[dict(ligne) for ligne in db.session.execute(text(requette),{"budget_id":params.get("budget_id")})]
   

    return jsonify({"success":True,"data":results})


#permet d'importer la signature d'un utilisateur
def integrer_signature(params):
    employe=db.session.query(Utilisateur).filter_by(id=params.form.get("id")).first()
    if 'fichiers[]' not in params.files: # on verifie si l'url contient des fichier et on les recupere
        return {"success":False}
    fichiers  = params.files.getlist('fichiers[]')
    for file in fichiers: # pour chaque fichier on recupere le contenu
        if file:
            employe.signature=base64.b64encode(file.read())
            save_changes(employe)
            save_trace(params.form.get("utilisateurId"),f"INTEGRATION DE SIGNATURE DE {str(employe.getNoms())}","INTEGRATION SIGNATURE")
            


    return {"success":True}

#permet d'importer la signature d'un utilisateur
def integrer_visa(params):
    employe=db.session.query(Utilisateur).filter_by(id=params.form.get("id")).first()
    if 'fichiers[]' not in params.files: # on verifie si l'url contient des fichier et on les recupere
        return {"success":False}
    fichiers  = params.files.getlist('fichiers[]')
    for file in fichiers: # pour chaque fichier on recupere le contenu
        if file:
            employe.visa=base64.b64encode(file.read())
            save_changes(employe)
            save_trace(params.form.get("utilisateurId"),f"INTEGRATION DU VISA DE {str(employe.getNoms())}","INTEGRATION SIGNATURE")
            


    return {"success":True}

def update_montantBudge(budget):
    #Mise à jour du montant de budget
    budget.montant=0
    for ligne in budget.lignebudgetaire_collection:
        budget.montant+=ligne.montant
    db.session.add(budget)
    db.session.commit() 

#permet de vérifier s'il ya disponibilité sur la ligne avant le collectif
def cheick_disponibiliteLigne(new_montant,montantDefinitifLigne,cumulEngagementLigne):
    val=True
    if(new_montant<montantDefinitifLigne and new_montant<cumulEngagementLigne ):
        val=False
    return val

def set_infos_collectif(collectif,ligneBudgetaire_id,utilisateur,action):
    collectif.ligneBudgetaire_id=ligneBudgetaire_id
    collectif.utilisateur_id=utilisateur.id
    collectif.dateEnregistrement=datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    collectif.statut="PROJET"
    collectif.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Projet de Collectif Budgétaire '+action+\
    ' </font> enregistré par <font color="#256FBC">'+utilisateur.getNoms()+'</font>.<br/><br/>'
    return collectif

def estVariation_montant(OLDdetailsDepense,detailsDepense):

    return (float(OLDdetailsDepense.quantite)!=float(detailsDepense.quantite)) or (float(OLDdetailsDepense.prixUnitaire)!=float(detailsDepense.prixUnitaire))

#lors de la modification, cette fonction renvoi l'objet ainsi que les modifications après avoir récupéré les nouveaux attributs du front 
def set_instance_attribut_updates(l_instance,estExlcution,listElement,params):
    les_modifications=""
    OLDinstance= copy.deepcopy(l_instance)
    for p in params:
        valeur=params.get(p)
        if(valeur=='true'):
            valeur=1
        elif(valeur=='false'):
            valeur=0
        elif(valeur==''):
            valeur=None 
        if(estExlcution) :
            if(p not in listElement):
                les_modifications=set_modification(les_modifications,OLDinstance,valeur,p)
        else:
            if(p in listElement):
                les_modifications=set_modification(les_modifications,OLDinstance,valeur,p)
        
        setattr(l_instance,p,valeur)

    return l_instance, les_modifications

def set_modification(les_modifications,OLDinstance,valeur,p):
    oldValeur=getattr(OLDinstance,p)
    if(type(oldValeur) is float):
        oldValeur=int(oldValeur)
    if(str(valeur) != str(oldValeur)):
        les_modifications+= '<b>'+p+'</b> : '+str(oldValeur)+' -> '+str(valeur)+'<br/>'

    return les_modifications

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


