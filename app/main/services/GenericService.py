# les services génériques regroupent des méthodes qui traitent les requêtes CRUD parametrées (nom de la classe en paramètre), qui prennent en compte toutes les tables de la BD en une seule méthode
# pour que les méthodes génériques marchent, il faudra faire un import des classes qui sont susceptibles d'être appelé, obligatoirement faire import de db,Base à partir de app.main qui est égale à _init_.py
import os
import uuid
import datetime
import importlib
import re
import json
from flask import jsonify
from pymysql import NULL
from sqlalchemy import and_, null
from sqlalchemy import func
from sqlalchemy import text
from datetime import datetime
import string
import random
import pandas as pd
from flask import current_app


from app.main import db,Base
from app.main import black_listed_params
from app.main.models.GenericSchema import GenericSchema
from app.main.models.ged.conteneur import Conteneur
from app.main.models.generic.parametre import Parametre
from app.main.models.generic.utilisateur import Utilisateur
from app.main.models.generic.menu import Menu
from app.main.models.generic.droit import Droit
from app.main.models.generic.formulaire import Formulaire
from app.main.models.generic.sauvegarde import Sauvegarde
from app.main.models.generic.grille import Grille
from app.main.models.generic.liste_noire_jeton import ListeNoireJeton
from app.main.models.generic.profil import Profil
from app.main.models.generic.aide_faq import AideFaq
from app.main.models.generic.aide_document import AideDocument
from app.main.models.generic.trace import Trace
from app.main.models.generic.groupe import Groupe
from app.main.models.generic.aide_faq import AideFaq
from app.main.models.generic.parametre import Parametre
from app.main.models.generic.entite import Entite
from app.main.models.generic.etat import Etat
from app.main.models.generic.fonction import Fonction
from app.main.models.geb.fournisseur import Fournisseur
from app.main.models.geb.plafond import Plafond
from app.main.models.geb.compte_budgetaire import CompteBudgetaire
from app.main.models.geb.plan_strategique import PlanStrategique
from app.main.models.geb.programme import Programme
from app.main.models.geb.chapitre import Chapitre
from app.main.models.geb.sous_chapitre import SousChapitre
from app.main.models.geb.details_depense import DetailsDepense

from app.main.models.geb.budget import Budget 
from app.main.models.geb.imputation import Imputation
from app.main.models.geb.facture import Facture
from app.main.models.geb.collectif_budgetaire import CollectifBudgetaire 
from app.main.models.geb.depense import Depense 
from app.main.models.geb.besoin import Besoin 
from app.main.models.geb.ligne_budgetaire import LigneBudgetaire 
from app.main.models.geb.prevision_budgetaire import PrevisionBudgetaire 
from app.main.models.geb.ligne_prevision_budgetaire import LignePrevisionBudgetaire 
from app.main.models.geb.ligne_plan_strategique import LignePlanStrategique 
from app.main.models.geb.execution_plan_strategique import ExecutionPlanStrategique 
from app.main.models.geb.virement_budgetaire import VirementBudgetaire 

from app.main.models.geb.validation import Validation 
from app.main.models.geb.pieces_jointe import PiecesJointe 
from app.main.models.ged.sous_type_document import SousTypeDocument
from app.main.models.ged.demande import Demande  
from app.main.models.ged.document import Document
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

from app.main.models.gef.balance import Balance
from app.main.models.gef.compte import Compte
from app.main.models.gef.etat_financier import EtatFinancier
from app.main.models.gef.rubrique import Rubrique
from app.main.models.gef.sous_rubrique import SousRubrique
from app.main.models.gef.poste import Poste



from ..config import Config


def save_new(params): # cette méthode permet d'enregistrer ou de modifier un élément dans une table
    """ print("zzzzzzzzzzzzzzzzzzzzz")
    print(params) """
    classe_name=params.get('classe')
    table_name=classe_name.split('.')[1].upper()
    classe=str_to_class(classe_name) #récupération de la classe à partir du nom de la table
    classe_schema=GenericSchema(classe).add_schema().Schema(many=False) #définition du schéma d'affichage json à partir de la bibliothèque marshmallow
    new_instance = classe() 
    try:
            
        db.session.add(set_instance_attribut(params,new_instance,True))
        db.session.commit()
        #recuperer le dernier utilisateur et lui envoyer son mot de passe
        if (classe_name == "generic.Utilisateur"):
            save_infos_utilisateur(new_instance)
        #pour les sous_type_document il faut incrémenté le totalElement du parent du sous type après insertion de l'enfant
        if(classe_name=="ged.SousTypeDocument"  and params.get("sousTypeDocument_id")!=""):
            save_infos_SousTypeDocument(int(params.get("sousTypeDocument_id")))
        #envoi de mail pour les demande de document
        if (classe_name == "ged.Demande"):
            save_infos_demande(params)
        #pour armoire on crée les palettes et les casiers
        if(classe_name == "gec.Armoire"):
            save_infos_armoire(new_instance,'',True)
        #pour cconteneur
        if(classe_name == "gec.Cconteneur"):
            save_infos_cconteneur(new_instance,params,True)
        #pour lot courrier
        if(classe_name == "gec.LotCourrier"):
            save_infos_lotcourrier(new_instance,params,True)

        save_trace(params,f"Nouveau (le) <b>{new_instance}</b>", "AJOUT "+table_name)
        
        response_object = {'success': True,'data':classe_schema.dump(new_instance),'message': 'Enregistrement effectué avec succès.'}
    except Exception as e:
        save_trace(params,f"Log Erreur Ajout {new_instance} <b> {str(e)} </b>", "AJOUT "+table_name)
        response_object = {'success': False}  
    
    return response_object


def save_update(params): # cette méthode permet d'enregistrer ou de modifier un élément dans une table
    """ print("eeeeeeeeeee")
    print(params) """
    classe_name=params.get('classe')
    table_name=classe_name.split('.')[1].upper()
    classe=str_to_class(classe_name) #récupération de la classe à partir du nom de la table
    item =db.session.query(classe).filter_by(id=params.get('id')).first() 
    response_object = {'success': True}  
    if(item): # en cas de mise à jour
        try:
            #si  on change de compartiment pour un conteneur, les positionDansCompartiment des conteneurs du compartiment de provenance doivent décrémenter de valeur si leur position est > à celui qui quitte le comppartiment 
            if(classe_name == "ged.Conteneur"):
                save_infos_conteneur(params.get('compartiment_id'),item)
            #pour armoire on crée les palettes et les casiers
            if(classe_name == "gec.Armoire"):
                save_infos_armoire(item,params.get('code'),False)
             #pour cconteneur
            if(classe_name == "gec.Cconteneur"):
                save_infos_cconteneur(item,params,False)

            save_changes(set_instance_attribut(params,item,False))
            save_trace(params,f"Modification <b>{item}</b>", "MODIFICATION "+table_name)
            
        except Exception as e:
            save_trace(params,f"Log Erreur Modification {item} <b> {str(e)} </b>", "MODIFICATION "+table_name)
            response_object = {'success': False}
     
    
    return response_object

""" def save_new(params): # cette méthode permet d'enregistrer ou de modifier un élément dans une table
    
    classe_name=params.get('classe')
    table_name=classe_name.split('.')[1].upper()
    classe=str_to_class(classe_name) #récupération de la classe à partir du nom de la table
    classe_schema=GenericSchema(classe).add_schema().Schema(many=False) #définition du schéma d'affichage json à partir de la bibliothèque marshmallow
    new_instance = classe()
    item =db.session.query(classe).filter_by(id=params.get('id')).first()   
    if(item): # en cas de mise à jour
        try:
            #si  on change de compartiment pour un conteneur, les positionDansCompartiment des conteneurs du compartiment de provenance doivent décrémenter de valeur si leur position est > à celui qui quitte le comppartiment 
            if(classe_name == "ged.Conteneur"):
                save_infos_conteneur(params.get('compartiment_id'),item)
            #pour armoire on crée les palettes et les casiers
            if(classe_name == "gec.Armoire"):
                save_infos_armoire(item,params.get('code'),False)
             #pour cconteneur
            if(classe_name == "gec.Cconteneur"):
                save_infos_cconteneur(item,params,False)

            save_changes(set_instance_attribut(params,item,False))
            save_trace(params,f"Modification <b>{item}</b>", "MODIFICATION "+table_name)
            response_object = {'success': True}
        except Exception as e:
            save_trace(params,f"Log Erreur Modification {item} <b> {str(e)} </b>", "MODIFICATION "+table_name)
            response_object = {'success': False}
    else: # en cas d'une nouvelle insertion
        try:
            
            db.session.add(set_instance_attribut(params,new_instance,True))
            db.session.commit()
            #recuperer le dernier utilisateur et lui envoyer son mot de passe
            if (classe_name == "generic.Utilisateur"):
                save_infos_utilisateur(new_instance)
            #pour les sous_type_document il faut incrémenté le totalElement du parent du sous type après insertion de l'enfant
            if(classe_name=="ged.SousTypeDocument"  and params.get("sousTypeDocument_id")!=""):
                save_infos_SousTypeDocument(int(params.get("sousTypeDocument_id")))
            #envoi de mail pour les demande de document
            if (classe_name == "ged.Demande"):
                save_infos_demande(params)
            #pour armoire on crée les palettes et les casiers
            if(classe_name == "gec.Armoire"):
                save_infos_armoire(new_instance,'',True)
            #pour cconteneur
            if(classe_name == "gec.Cconteneur"):
                save_infos_cconteneur(new_instance,params,True)
            #pour lot courrier
            if(classe_name == "gec.LotCourrier"):
                save_infos_lotcourrier(new_instance,params,True)

            save_trace(params,f"Nouveau (le) <b>{new_instance}</b>", "AJOUT "+table_name)
            
            response_object = {'success': True,'data':classe_schema.dump(new_instance),'message': 'Enregistrement effectué avec succès.'}
        except Exception as e:
            save_trace(params,f"Log Erreur Ajout {item} <b> {str(e)} </b>", "AJOUT "+table_name)
            response_object = {'success': False}  
    
    return response_object """

def set_instance_attribut(params,instance,new): #permet d'ajouter les valeur des attributs à une instance à partir des valeurs url
    for p in params:
        if(new and p=="id"): # si nouveau ne pas récuperer l'id de l'instance
            pass
        else:
            if(p=="positionDansCasier"):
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

def NomDeLaTable(param):
    tableSplite=param.split('.')
    return  tableSplite[0]+'_'+ tableSplite[1].lower()

def save_infos_lotcourrier(le_Lot,param,new):
    if(new):
        lesUrls = ""
        lesNbresPages = ""
        le_Lot.lesConcernes = '-'+str(le_Lot.utilisateur.id)+'-'
        le_Lot.trace = '<b>Le '+datetime.now().strftime('%d/%m/%Y à %H:%M:%S')+' -<font color="red"> COURRIER '+\
            le_Lot.typeLot+'</font></b> créé par <font color="#256FBC">'+le_Lot.utilisateur.getNoms()+'</font>.<br/>'
        le_Lot.dateCreation = datetime.now().strftime('%d/%m/%Y %H:%M:%S')
        le_Lot.reference    = le_Lot.typeLot+datetime.now().strftime('%y%m%d%H%M')+'U'+str(le_Lot.utilisateur.id)
        for idc in le_Lot.lesCourriersIds.split(','):
            le_courrier=None
            if (idc!=''):
                if(le_Lot.typeLot == 'CA'):#récupération du courrier si arrivee ou départ
                    le_courrier=db.session.query(CourrierArrivee).filter_by(id=idc).first()
                else:
                    le_courrier=db.session.query(CourrierDepart).filter_by(id=idc).first() 
                lesUrls += "-" + le_courrier.url
                lesNbresPages += "-" + str(le_courrier.nombrePages)
        le_Lot.urls = lesUrls.replace('-','',1) #on enleve la première occurence de '-'
        le_Lot.lesNombrePages = lesNbresPages.replace('-','',1)
        save_changes(le_Lot)
    else:
        lesModificationsEffectuees=""
        le_Lot.trace += '<b>Le '+datetime.now().strftime('%d/%m/%Y à %H:%M:%S')+' -</b> Modifié par <font color="#256FBC">'+\
        le_Lot.utilisateur.getNoms()+'</font>.<br/><u>Modifications Effectuées</u> :<br/>'+lesModificationsEffectuees+'<br/><br/>'



def save_infos_cconteneur(l_cconteneur,params,new):
    if(new):#si nouveau
        annee=datetime.now().year
        l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("lastUserId")).first()
        #on récupère l'incrément du type de cconteneur dans le posteEnregistrement
        if(l_utilisateur.posteenregistrement):
            l_increment=getattr(l_utilisateur.posteenregistrement,"increment"+l_cconteneur.type)
            numOrdre=str(l_increment).zfill(4)# formatage sur 4 caractère
            l_cconteneur.etat='COURANT'
            l_cconteneur.code=l_utilisateur.posteenregistrement.code+"/"+l_cconteneur.type[0]+numOrdre+"/"+str(annee)
            l_cconteneur.createur=l_utilisateur.getNoms()
            if(l_cconteneur.casier):
                if(not l_cconteneur.positionDansCasier):
                    l_cconteneur.positionDansCasier=l_cconteneur.casier.prochainePositionLibre
                l_cconteneur.casier.prochainePositionLibre+=1
                save_changes(l_cconteneur)
            l_increment+=1
            setattr(l_utilisateur.posteenregistrement,"increment"+l_cconteneur.type,l_increment)
            save_changes(l_utilisateur)
    else:#si mis à jour
        if(params.get("casier_id")!=l_cconteneur.casier_id):
            newCasier=db.session.query(Casier).filter_by(id=params.get("casier_id")).first()
            l_cconteneur.positionDansCasier=newCasier.prochainePositionLibre
            newCasier.prochainePositionLibre+=1
            for cconteneur in l_cconteneur.casier.cconteneur_collection:
                if(cconteneur.positionDansCasier > l_cconteneur.positionDansCasier):
                    cconteneur.positionDansCasier-=1
                    save_changes(cconteneur)        
            l_cconteneur.casier.prochainePositionLibre-=1
            
    
    

def save_infos_armoire(l_armoire,code,new):
    if(new):#si nouveau
        for i in  range(l_armoire.nombrePalettes): #creation des palettes
            newPalette=Palette(armoire_id=l_armoire.id,code=l_armoire.code+'-P'+str(i+1),nombreCasiers=l_armoire.nombreCasiersParPalette)
            db.session.add(newPalette)
            db.session.commit()
            db.session.flush()
            for x in range(newPalette.nombreCasiers):#creation des casiers pour chaque palette
                newCasier=Casier(palette_id=newPalette.id,code=newPalette.code+'-C'+str(x+1),capacite=l_armoire.capaciteCasier)
                newCasier.idBureau= l_armoire.posteenregistrement.id
                newCasier.description= newPalette.code+'-C'+str(x+1)+ " ["+l_armoire.description+"]"
                newCasier.prochainePositionLibre= 1
                db.session.add(newCasier)
                db.session.commit()
                db.session.flush()
    else:
        if(code!=l_armoire.code):#si mise à jour et si le code de l'armoire change
            for palette in l_armoire.palette_collection:#parcours des palette pour intégrer le nouveau code
                palette.code=palette.code.replace(l_armoire.code,code)
                save_changes(palette)
                for casier in palette.casier_collection:#parcours des casiers pour intégrer le nouveau code
                    casier.code=casier.code.replace(l_armoire.code,code)
                    casier.description=casier.code+' [ '+l_armoire.posteenregistrement.code+' : '+l_armoire.posteenregistrement.libelle+' ]'
                    save_changes(casier)


def save_infos_demande(params):
    le_document=db.session.query(Document).filter_by(id=params.get("document_id")).first()
    l_utilisateur=db.session.query(Utilisateur).filter_by(id=params.get("requerant_id")).first()
    l_utilisateur.Send_Mail_Requete_Document(l_utilisateur,le_document)

def save_infos_SousTypeDocument(sousTypeDocument_id):
    sous_type_document_parent=db.session.query(SousTypeDocument).filter_by(id=sousTypeDocument_id).first()
    sous_type_document_parent.totalElements+=1
    save_changes(sous_type_document_parent)

def save_infos_utilisateur(new_instance):
    new_instance.motDePasse=generer_mot_aleatoir()
    if(new_instance.Send_Mail_New_Password()):
        save_changes(new_instance)

def save_infos_conteneur(compartiment_id,item):
    if(compartiment_id and compartiment_id!=""):
        if(int(compartiment_id)!=item.compartiment_id):
            db.session.execute(text("UPDATE ged_conteneur SET positionDansCompartiment=positionDansCompartiment-1 WHERE  \
            compartiment_id=:compartimentid AND positionDansCompartiment> :position"),\
                {"compartimentid":item.compartiment_id,"position":item.positionDansCompartiment})

def reinitialiser_MDP_utilisateur(params): # on récupère l'utilisateur dont on veut changer le mot de passe par son id, on lui attribue un mot de passe aléatoir de 8 caractère et on lui envoie dans son mail
    User_to_be_changed=db.session.query(Utilisateur).filter_by(id=params.get("id")).first()
    User_to_be_changed.motDePasse=generer_mot_aleatoir()
    User_to_be_changed.lastUserId=int(params.get("lastUserId"))
    if(User_to_be_changed.Send_Mail_New_Password()):
        save_changes(User_to_be_changed)
        save_trace(params,f"UTILISATEUR Mot de passe de <b>{User_to_be_changed.getNoms()}</b> réinitialisé",\
        "REINITIALISATION MOT DE PASSE")
    else:
        return {"success":False}
    return {"success":True}



""" def get_all(params): #ceci fait un getAll quelque soit la table ou la vue passée en parametre
    if (params.get('vue')):
        latable=params.get('vue')
    else:
        latable=str_to_snake_case(params.get('classe')).replace('.','')
    #formation de la requete SELECT
    requette = "SELECT * FROM "+latable+" WHERE "
    for p in params: # Parcour de la liste des parametre de filtre pour definir les condiditions de la requete
        if(p not in black_listed_params):# black_listed_params est défini dans _init_.py
            if("_id" in p or "Id" in p or p == "id"): # si le parametre du filtre contient ces vaveurs c'est une égalité autrement un LIKE
                requette += p + " = "+params.get(p)+" AND "
            else:
                requette += p + " LIKE '"+params.get(p)+"%' AND "
        if (p in ["entite_id","budget_id","typeDocument_id","typeCourrierArrivee_id","typeCourrierDepart_id","sousTypeCourrierArrivee_id","sousTypeCourrierDepart_id"]):
            requette += p + " = "+params.get(p)+" AND "
        if (p== "lesConcernes"):
            requette+=p+" like '"+params.get(p)+"%' AND "
        if (p== "leStatut"):
            requette+="statut like '"+params.get(p)+"%' AND "    
        if (p== 'sousTypeDocument_id'):
            if(params.get("parcoursEnProfondeur")=='1'):
                requette += " sousTypeDocument_id in ("+getSousTypeDocumentIds(params.get(p)).replace(' ',',')+") and "
            else:
                requette += p+" = '"+params.get(p)+"' and "
			
        if (p== "ids"):
            requette +=  " id IN ("+params.get(p)+") AND "
        if (p== "statuts"):
            requette +=  " statut IN ('"+params.get(p).replace(",","','")+"') AND "
        
    requette+="1"
    requetteTotal = requette.replace("navrcf","%").replace("*","count(*) as total")

    if(params.get("lastRecords") and params.get("start")):  
        requette+=" ORDER BY id DESC LIMIT "+params.get("lastRecords")+" OFFSET "+params.get("start")
    elif (params.get("limit") and params.get("start")):
        if (params.get("sortField") and params.get("sortOrder")): 
            requette+=" ORDER BY "+params.get("sortField")
            if params.get("sortOrder")=="0":
                requette+="  DESC "
            else: 
                requette+=" ASC"    
        requette+=" LIMIT "+params.get("limit")+" OFFSET "+params.get("start")
    else:
        lalimite="10000000000"
        ledebut="0"
        requette+=" LIMIT "+lalimite+" OFFSET "+ledebut
    
    requette=requette.replace("navrcf","%") #navrcf est une codification dans l'url pour délimiter le % dans la requete LIKE
    requette  = requette.replace("/i%","%")
    requette  = requette.replace("/","%")
    
    
    db.session.expire_all()
    db.session.remove()
    results=[dict(ligne) for ligne in db.session.execute(requette)]

    return jsonify({"data":results,"total":db.session.execute(requetteTotal).first()[0]})
 """

def get_all(params):
    # Validation de la table/vue
    if params.get('vue'):
        latable = params.get('vue')
        # Validation du nom de table
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', latable):
            return jsonify({"error": "Nom de table invalide"}), 400
    else:
        latable = str_to_snake_case(params.get('classe', '')).replace('.', '')
        if not latable or not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', latable):
            return jsonify({"error": "Nom de classe invalide"}), 400

    # Construction sécurisée de la requête
    conditions = []
    query_params = {}
    param_count = 0
    
    for p in params:
        value = params.get(p).replace("navrcf","%").replace("/i%","%").replace("/","%") #navrcf est une codification dans l'url pour délimiter le % dans la requete LIKE
        if p not in black_listed_params:
            if value is None:
                continue
                
            # Pour les champs ID - utilisation de paramètres nommés
            if any(id_key in p.lower() for id_key in ['_id', 'id']):
                if value.isdigit():  # Validation que c'est bien un nombre
                    param_name = f"param_{param_count}"
                    conditions.append(f"{p} = :{param_name}")
                    query_params[param_name] = int(value)
                    param_count += 1
            else:
                # Pour les LIKE - échappement des caractères spéciaux
                param_name = f"param_{param_count}"
                conditions.append(f"{p} LIKE :{param_name}")
                query_params[param_name] = f"{value}%"
                param_count += 1
        
        # Gestion des cas spécifiques avec validation
        if p in ["entite_id", "budget_id", "typeDocument_id", "typeCourrierArrivee_id", 
                "typeCourrierDepart_id", "sousTypeCourrierArrivee_id", "sousTypeCourrierDepart_id"]:

            if value and value.isdigit():
                param_name = f"param_{param_count}"
                conditions.append(f"{p} = :{param_name}")
                query_params[param_name] = int(value)
                param_count += 1
        
        if p == "lesConcernes":
            if value:
                param_name = f"param_{param_count}"
                conditions.append(f"{p} LIKE :{param_name}")
                query_params[param_name] = f"{value}%"
                param_count += 1
        
        if p == "leStatut":
            if value:
                param_name = f"param_{param_count}"
                conditions.append(f"statut LIKE :{param_name}")
                query_params[param_name] = f"{value}%"
                param_count += 1
        
        if p == "sousTypeDocument_id":
            if value and value.isdigit():
                if params.get("parcoursEnProfondeur") == '1':
                    sous_type_ids = getSousTypeDocumentIds(value)
                    # Validation que ce sont bien des nombres
                    id_list = [int(x.strip()) for x in sous_type_ids.split() if x.strip().isdigit()]
                    if id_list:
                        # CORRECTION : Utiliser FIND_IN_SET pour MySQL ou créer une condition OR
                        if len(id_list) == 1:
                            param_name = f"param_{param_count}"
                            conditions.append(f"sousTypeDocument_id = :{param_name}")
                            query_params[param_name] = id_list[0]
                            param_count += 1
                        else:
                            # Solution avec multiples OR pour MySQL
                            or_conditions = []
                            for idx, id_val in enumerate(id_list):
                                param_name = f"param_{param_count}"
                                or_conditions.append(f"sousTypeDocument_id = :{param_name}")
                                query_params[param_name] = id_val
                                param_count += 1
                            conditions.append(f"({' OR '.join(or_conditions)})")
                else:
                    param_name = f"param_{param_count}"
                    conditions.append(f"{p} = :{param_name}")
                    query_params[param_name] = int(value)
                    param_count += 1
        
        if p == "ids":
            if value:
                # Validation que ce sont bien des nombres séparés par des virgules
                try:
                    id_list = [int(x.strip()) for x in value.split(',')]
                    param_names = []
                    for id_val in enumerate(id_list):
                        param_name = f"param_{param_count}"
                        param_names.append(f":{param_name}")
                        query_params[param_name] = id_val
                        param_count += 1
                    conditions.append(f"id IN ({', '.join(param_names)})")
                except ValueError:
                    continue  # Ignorer si format invalide
        
        if p == "statuts":
            if value:
                # Validation des statuts
                statut_list = [s.strip() for s in value.split(',')]
                # Échappement basique pour éviter les injections
                safe_statuts = []
                for statut in statut_list:
                    if re.match(r'^[a-zA-Z0-9_\- ]+$', statut):
                        safe_statuts.append(statut)
                
                if safe_statuts:
                    param_names = []
                    for statut_val in safe_statuts:
                        param_name = f"param_{param_count}"
                        param_names.append(f":{param_name}")
                        query_params[param_name] = statut_val
                        param_count += 1
                    conditions.append(f"statut IN ({', '.join(param_names)})")

    # Construction finale de la requête
    if conditions:
        where_clause = " AND ".join(conditions)
    else:
        where_clause = "1 = 1"  # Condition toujours vraie si pas de filtres
    
    requette = f"SELECT * FROM {latable} WHERE {where_clause}"
    requetteTotal = f"SELECT COUNT(*) as total FROM {latable} WHERE {where_clause}"


    # Gestion de la pagination et tri
    pagination_params = {}
    if params.get("lastRecords") and params.get("start"):
        if params.get("lastRecords").isdigit() and params.get("start").isdigit():
            requette += " ORDER BY id DESC LIMIT :limit OFFSET :offset"
            pagination_params['limit'] = int(params.get("lastRecords"))
            pagination_params['offset'] = int(params.get("start"))
    elif params.get("limit") and params.get("start"):
        if params.get("limit").isdigit() and params.get("start").isdigit():
            # Gestion du tri sécurisé
            if params.get("sortField") and params.get("sortField")!="null":
                sort_field = params.get("sortField")
                # Validation du nom de champ pour le tri
                if re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', sort_field):
                    requette += f" ORDER BY {sort_field}"
                    if params.get("sortOrder") == "0":
                        requette += " DESC"
                    else:
                        requette += " ASC"
            
                
              
            requette += " LIMIT :limit OFFSET :offset"
            pagination_params['limit'] = int(params.get("limit"))
            pagination_params['offset'] = int(params.get("start"))
    else:
        # Limites par défaut sécurisées
        requette += " LIMIT :limit OFFSET :offset"
        pagination_params['limit'] = 10000000000
        pagination_params['offset'] = 0

    # Fusion des paramètres de requête et de pagination
    all_params = {**query_params, **pagination_params}

    # Exécution sécurisée
    try:
        db.session.expire_all()
        db.session.remove()
        
        # Exécution avec paramètres nommés
        results = [dict(ligne) for ligne in db.session.execute(text(requette), all_params)]
        total_result = db.session.execute(text(requetteTotal), query_params).first()
        total = total_result[0] if total_result else 0
        
        return jsonify({"data": results, "total": total})
    
    except Exception as e:
        # Log l'erreur mais ne pas révéler de détails sensibles
        print(f"Erreur base de données: {e}")
        return jsonify({"error": "Erreur lors de l'exécution de la requête"}), 500
    

""" def listerOr(params): # à la différence de getAll, listerOr permet de faire une recherche global dans les colonne d'une table
    if (params.get('vue')):
        latable=params.get('vue')
    else:
        latable=str_to_snake_case(params.get('classe')).replace('.','')
    conditionAnd = ""
    conditionOr  = ""
    requette = "SELECT * FROM "+latable
    for p in params: # Parcour de la liste des parametre de filtre pour definir les condiditions de la requete
        if(p not in black_listed_params):
            if("_id" in p or "Id" in p or p == "id"):
                conditionOr += p + " = '"+params.get(p)+"' OR "
            else:
                if(p=='motsCles'):
                    conditionOr+="("
                    for critere in params.get(p).lstrip().rstrip().split(" "):
                        conditionOr +=p+" LIKE '%"+critere+"%' AND "
                    conditionOr+=" 1) OR "
                else:
                    conditionOr += p + " LIKE '%"+params.get(p).replace(" ", "%")+"%' OR "
        if (p== "leStatut"):
            conditionOr += " statut LIKE '%"+params.get(p).replace(" ", "%")+"%' OR "
        
        if (p in ["entite_id","budget_id","typeDocument_id","typeCourrierArrivee_id","typeCourrierDepart_id","sousTypeCourrierArrivee_id","sousTypeCourrierDepart_id"] and params.get(p) != 'null'):
            conditionAnd += " and "+ p +" = "+params.get(p)
        if (p== "lesConcernes"):
            if(conditionAnd != ""):
                conditionAnd += " and "+ p+" like '%"+params.get(p)+"%'"
            else:
                conditionAnd += p+" like '%"+params.get(p)+"%'"
        
            		
        if (p== 'sousTypeDocument_id'):
            if(params.get("parcoursEnProfondeur")=='1'):
                conditionAnd += " sousTypeDocument_id in ("+getSousTypeDocumentIds(params.get(p)).replace(' ',',')+") "
            else:
                conditionAnd += p+" = '"+params.get(p)+"' "
        if (p== "ids"):
            requette +=  " id IN ("+params.get(p)+") OR "
    if (conditionOr != ""):
        requette += " where (" + conditionOr + " 0) "
        if (conditionAnd != ""):
            requette += " and "+ conditionAnd
    else:
        if (conditionAnd != ""):
            requette += " where "+ conditionAnd
    requetteData = requette
    requetteTotal = requetteData.replace("and  and", "and").replace("*","count(*) as total")
    if(params.get("lastRecords")): # quand on doit afficher plusieures pages lastRecords contient la dernière page affiché
        if(params.get("lastRecords")=="0") : 
            requetteData+=" ORDER BY id DESC LIMIT "+params.get("limit")+" OFFSET "+params.get("start")
        else:
            requetteData+=" ORDER BY id DESC LIMIT "+params.get("lastRecords")+" OFFSET "+params.get("start")

    elif (params.get("limit") and params.get("start")):
        if (params.get("sortField") and params.get("sortOrder")): 
            requette+=" ORDER BY "+params.get("sortField")
            if params.get("sortOrder")=="0":
                requette+="  DESC "
            else: 
                requette+=" ASC"     
        requetteData+=" LIMIT "+params.get("limit")+" OFFSET "+params.get("start")
    else:
        lalimite="10"
        ledebut="0"
        requetteData+=" LIMIT "+lalimite+" OFFSET "+ledebut
    requetteData = requetteData.replace("where  and", "where ")
    requetteData = requetteData.replace("and  and", "and")
    db.session.expire_all()
    db.session.remove()
    results=[dict(ligne) for ligne in db.session.execute(requetteData)]
    

    return jsonify({"data":results,"total":db.session.execute(requetteTotal).first()[0]}) """

def listerOr(params):
    """
    Version sécurisée de listerOr avec protection contre les injections SQL
    """
    # Validation de la table/vue
    if params.get('vue'):
        latable = params.get('vue')
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', latable):
            return jsonify({"error": "Nom de table invalide"}), 400
    else:
        latable = str_to_snake_case(params.get('classe', '')).replace('.', '')
        if not latable or not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', latable):
            return jsonify({"error": "Nom de classe invalide"}), 400

    # Construction sécurisée des conditions
    conditions_or = []
    conditions_and = []
    query_params = {}
    param_count = 0

    for p in params:
        value = params.get(p)
        if p not in black_listed_params:
            
            if value is None:
                continue

            # Pour les champs ID
            if any(id_key in p.lower() for id_key in ['_id', 'id']):
                if str(value).isdigit():
                    param_name = f"or_param_{param_count}"
                    conditions_or.append(f"{p} = :{param_name}")
                    query_params[param_name] = int(value)
                    param_count += 1
            else:
                # Pour les champs texte avec LIKE
                if p == 'motsCles':
                    # Traitement spécial pour les mots-clés
                    mots_cles = [mot.strip() for mot in value.split() if mot.strip()]
                    if mots_cles:
                        mot_conditions = []
                        for idx, mot in enumerate(mots_cles):
                            param_name = f"mot_cle_{param_count}_{idx}"
                            mot_conditions.append(f"{p} LIKE :{param_name}")
                            query_params[param_name] = f"%{mot}%"
                        conditions_or.append("(" + " AND ".join(mot_conditions) + ")")
                        param_count += 1
                else:
                    param_name = f"or_param_{param_count}"
                    conditions_or.append(f"{p} LIKE :{param_name}")
                    query_params[param_name] = f"%{value.replace(' ', '%')}%"
                    param_count += 1

        # Conditions AND spécifiques
        if p == "leStatut":
            if value:
                param_name = f"and_param_{param_count}"
                conditions_and.append(f"statut LIKE :{param_name}")
                query_params[param_name] = f"%{value.replace(' ', '%')}%"
                param_count += 1

        if p in ["entite_id", "budget_id", "typeDocument_id", "typeCourrierArrivee_id", 
                "typeCourrierDepart_id", "sousTypeCourrierArrivee_id", "sousTypeCourrierDepart_id"]:
            if value and value != 'null' and str(value).isdigit():
                param_name = f"and_param_{param_count}"
                conditions_and.append(f"{p} = :{param_name}")
                query_params[param_name] = int(value)
                param_count += 1

        if p == "lesConcernes":
            if value:
                param_name = f"and_param_{param_count}"
                conditions_and.append(f"{p} LIKE :{param_name}")
                query_params[param_name] = f"%{value}%"
                param_count += 1

        if p == "sousTypeDocument_id":
            if value and str(value).isdigit():
                if params.get("parcoursEnProfondeur") == '1':
                    sous_type_ids = getSousTypeDocumentIds(value)
                    # Validation des IDs
                    id_list = [int(x.strip()) for x in sous_type_ids.split() if x.strip().isdigit()]
                    if id_list:
                        param_names = []
                        for idx, id_val in enumerate(id_list):
                            param_name = f"and_param_{param_count}_{idx}"
                            param_names.append(f":{param_name}")
                            query_params[param_name] = id_val
                        conditions_and.append(f"sousTypeDocument_id IN ({', '.join(param_names)})")
                        param_count += 1
                else:
                    param_name = f"and_param_{param_count}"
                    conditions_and.append(f"{p} = :{param_name}")
                    query_params[param_name] = int(value)
                    param_count += 1

        if p == "ids":
            if value:
                try:
                    id_list = [int(x.strip()) for x in value.split(',') if x.strip().isdigit()]
                    if id_list:
                        param_names = []
                        for idx, id_val in enumerate(id_list):
                            param_name = f"or_param_{param_count}_{idx}"
                            param_names.append(f":{param_name}")
                            query_params[param_name] = id_val
                        conditions_or.append(f"id IN ({', '.join(param_names)})")
                        param_count += 1
                except ValueError:
                    continue

    # Construction de la requête principale
    requette = f"SELECT * FROM {latable}"
    where_conditions = []

    # Combinaison des conditions OR et AND
    if conditions_or:
        where_conditions.append("(" + " OR ".join(conditions_or) + ")")
    
    if conditions_and:
        where_conditions.extend(conditions_and)

    if where_conditions:
        requette += " WHERE " + " AND ".join(where_conditions)

    # Requête pour le total
    requetteTotal = f"SELECT COUNT(*) as total FROM {latable}"
    if where_conditions:
        requetteTotal += " WHERE " + " AND ".join(where_conditions)

    # Gestion de la pagination et tri
    pagination_params = {}
    requetteData = requette

    if params.get("lastRecords"):
        if params.get("lastRecords") == "0" and params.get("limit") and params.get("start"):
            if params.get("limit").isdigit() and params.get("start").isdigit():
                requetteData += " ORDER BY id DESC LIMIT :limit OFFSET :offset"
                pagination_params['limit'] = int(params.get("limit"))
                pagination_params['offset'] = int(params.get("start"))
        elif params.get("lastRecords").isdigit() and params.get("start"):
            if params.get("start").isdigit():
                requetteData += " ORDER BY id DESC LIMIT :limit OFFSET :offset"
                pagination_params['limit'] = int(params.get("lastRecords"))
                pagination_params['offset'] = int(params.get("start"))

    elif params.get("limit") and params.get("start"):
        if params.get("limit").isdigit() and params.get("start").isdigit():
            # Gestion du tri sécurisé
            if params.get("sortField"):
                sort_field = params.get("sortField")
                if re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', sort_field):
                    requetteData += f" ORDER BY {sort_field}"
                    if params.get("sortOrder") == "0":
                        requetteData += " DESC"
                    else:
                        requetteData += " ASC"
            
            requetteData += " LIMIT :limit OFFSET :offset"
            pagination_params['limit'] = int(params.get("limit"))
            pagination_params['offset'] = int(params.get("start"))
    else:
        # Valeurs par défaut sécurisées
        requetteData += " LIMIT :limit OFFSET :offset"
        pagination_params['limit'] = 10
        pagination_params['offset'] = 0

    # Fusion des paramètres
    all_params = {**query_params, **pagination_params}

    # Exécution sécurisée
    try:
        db.session.expire_all()
        db.session.remove()
        
        # Exécution de la requête de données
        results = [dict(ligne) for ligne in db.session.execute(text(requetteData), all_params)]
        
        # Exécution de la requête de total (sans paramètres de pagination)
        total_result = db.session.execute(text(requetteTotal), query_params).first()
        total = total_result[0] if total_result else 0
        
        return jsonify({"data": results, "total": total})
    
    except Exception as e:
        print(f"Erreur base de données: {e}")
        return jsonify({"error": "Erreur lors de l'exécution de la requête"}), 500

def getMesSousTypeDocumentIds(idstd):
    resultat = ""
    les_std=db.session.query(SousTypeDocument).filter_by(id=int(idstd)).first().soustypedocument_collection
    for std in les_std:
        resultat += str(std.id)+" "
        resultat += getMesSousTypeDocumentIds(std.id)
    return resultat

def getSousTypeDocumentIds(id):
	return getMesSousTypeDocumentIds(id) + id
	
	
def retrieve_modules(userid,le_module): # permet de recupérer et organiser l'affichage du menu
    user=db.session.query(Utilisateur).filter_by(id=userid).first()
    if user :  #on recupère les code_droit de l'utilisateur puis on récupere les menu correspondant à ce code dans la table menu
        droits=user.droits('C')
        menus=db.session.query( Menu.codeDroit,Menu.text_,Menu.ordre,Menu.icone,Menu.module).filter(Menu.xtypeEcran== None).distinct()\
                        .filter(Menu.codeDroit.in_(list(droits))).filter(Menu.module.like('%'+le_module+'%')).order_by(Menu.ordre.asc()).all()
        menu_schema=GenericSchema(Menu).add_schema().Schema(many=True)
        
        result = [{"text_":"TABLEAU DE BORD"}] #formation du json pour l'affichage des menus
        for module in menu_schema.dump(menus):
            module['expanded']=True
            cond="{}%".format(module['codeDroit']+'\_')
            m=db.session.query(Menu)\
                .filter(Menu.codeDroit.like(cond))\
                .filter(Menu.module.like('%'+le_module+'%'))\
                .filter(Menu.codeDroit.in_(list(droits)))\
                .order_by(Menu.ordre.asc())\
                .all()
            t=[]
            for item in m:
                if item.leaf==1: 
                    item.leaf=True 
                else:
                    item.leaf=False
                t.append(item)
            module['children']= menu_schema.dump(t)
            result.append(module)
                    
        return result

def get_menu(params):
    idUtilisateur=params.get('idUtilisateur')
    module=params.get('module')
    #retrieve_modules(idUtilisateur,module)
    response_object = {
        'root':
            {
                'expanded':True,
                'children': retrieve_modules(idUtilisateur,module)

            }
    }
    return response_object

def get_elements(params):# s[0].upper() + s[1:]
    maitre_id=params.get("maitreId")
    classe_maitre_name=params.get("maitre").split(".")[0]+'.'+params.get("maitre").split(".")[1][0].upper()+params.get("maitre").split(".")[1][1:]
    classe_details_name=params.get("maitre").split(".")[0]+'.'+params.get("details")[:-1][0].upper()+params.get("details")[:-1][1:]
    details=params.get("details")[:-1].lower()+"_collection"
    classe_maitre=str_to_class(classe_maitre_name)
    classe_details=str_to_class(classe_details_name)
    detailsSchema=GenericSchema(classe_details).add_schema().Schema(many=True)
    
    db.session.expire_all()
    db.session.remove()
    MonObjet=db.session.query(classe_maitre).filter_by(id=maitre_id).first()
    return jsonify(detailsSchema.dump(getattr(MonObjet,details)))




def get_element(params):# ici on a deux tables dont l'une contient la clé étrangère, on veut recupéré les éléments de la table étrangère en connaissant son nom, l'id de la table hote, le nom de la table hote
    id_hote=params.get("idHote")
    hote=params.get("hote")
    la_table_hote=hote.split(".")[0]+"_"+hote.split(".")[1]

    etrangere=params.get("etrangere")
    la_table_etrangere=etrangere.split(".")[0]+"_"+etrangere.split(".")[1]
    cle_primaire=etrangere.split(".")[1]+"_id"# on forme la clé primaire de la table étrangère

    classe_name=etrangere
    classe=str_to_class(classe_name)
    classe_schema=GenericSchema(classe).add_schema().Schema(many=False)
    
    query="SELECT * FROM "+la_table_etrangere+"  WHERE \
    id IN (SELECT "+cle_primaire+" FROM "+la_table_hote+" WHERE id="+id_hote+")"

    elements=db.session.query(classe).from_statement(text(query)).first()
    return classe_schema.dump(elements)


def get_groupes_droit(params):# retourne les droits d'un groupe
    id_droit=params.get("id")
    elements=db.session.query(Groupe).from_statement(text("SELECT DISTINCT g.* FROM generic_groupe g \
    JOIN generic_profil p ON g.profil_id=p.id \
    JOIN generic_profil_droits pd ON pd.Profil_id=p.id \
    JOIN generic_droit d ON pd.Droit_id=d.id  \
    WHERE d.id=:droitid")
    ).params(droitid=id_droit).all()
    groupe_schema=GenericSchema(Groupe).add_schema().Schema(many=True)

    return jsonify(groupe_schema.dump(elements))


def get_droits_utilisateur(params):#retourne les droits d'un utilisateur
    userid=params.get("id")
    user=db.session.query(Utilisateur).filter_by(id=userid).first()
    if user :
        droits=user.droits('ALL') #ceci est defini dans la classe user
        droisSchema=GenericSchema(Droit).add_schema().Schema(many=True)
        return jsonify(droisSchema.dump(droits))

def get_utilisateurs_droit(params):#retourne les utilisateur qui possèdent ce droit
    droit_id=params.get("id")
    utilisateurs= db.session.query(Utilisateur).from_statement(text("SELECT U.* FROM generic_utilisateur \
    U , generic_profil_droits PD , generic_groupe_utilisateurs GU, generic_profil P, generic_droit \
    D, generic_groupe G WHERE U.id = GU.Utilisateur_id AND GU.Groupe_id=G.id AND G.profil_id= P.id \
    AND PD.Profil_id = P.id AND PD.Droit_id = D.id AND D.id =:droitid GROUP BY U.id")).params(droitid=droit_id).all()
    utilisateur_schema=GenericSchema(Utilisateur).add_schema().Schema(many=True)
    
    return jsonify(utilisateur_schema.dump(utilisateurs))

def get_all_codes_droits(): # retourne tout les code de la table droit
    droits=db.session.query(Droit).all()
    return jsonify([it.code for it in droits])

def get_droits_groupe(params):# retourne les droits d'un groupe
    id_groupe=params.get("id")
    droits=db.session.query(Groupe).filter_by(id=id_groupe).first().profil.droit_collection
    droit_schema=GenericSchema(Droit).add_schema().Schema(many=True)  
    return jsonify(droit_schema.dump(droits))

# retourne les autres utilisateur du meme groupe, des groupes lié à ces groupe et aux groupes accessibles à tous
def get_collabo_groupeCollabo(params,isGroupe):
    """ print("aaaaaaaaaaaaaaaaa")
    print(params) """
    groupes=sorted(get_groupes_collaborateurs(params),key=lambda groupe: groupe.ordre)
    if(isGroupe):#si groupe on retourne les groupe collabo
        groupe_schema=GenericSchema(Groupe).add_schema().Schema(many=True)
        return jsonify(groupe_schema.dump(groupes))
    #autrement on retourne les utilisateurs de ces groupes
    all_utilisateurs=[]
    for le_group in groupes:
        all_utilisateurs+=le_group.utilisateur_collection
        
    all_utilisateurs=sorted(list(set(all_utilisateurs)),key=lambda user: user.ordre)

    utilisateurs = filter(lambda user: user.id!= int(params.get("id")), all_utilisateurs)
    
    utilisateur_schema=GenericSchema(Utilisateur).add_schema().Schema(many=True) 

    return jsonify(utilisateur_schema.dump(utilisateurs))


def get_groupes_collaborateurs(params):# retourne les groupe de utilisateur, des groupes lié à ces groupe et aux groupes accessibles à tous
    user=db.session.query(Utilisateur).filter_by(id=params.get("id")).first()
    groupes=[]
    groupes+=user.groupe_collection
    groupes_immediats=groupes
    for le_group in groupes_immediats: #récupération des groupe liés à chaque groupe
        if(le_group.groupe_id):
            groupes.append(db.session.query(Groupe).filter_by(id=le_group.groupe_id).first())
    #recupération des groupes accessibles à tous
    groupes+=db.session.query(Groupe).filter_by(accessibleAtous=1).all()
    groupes=list(set(groupes))#elimination des doublons

    return groupes

def get_total_count(params): #retourne total élément d'une table
    classe_name=params.get('classe')
    classe=str_to_class(classe_name)
    #count=db.session.query(func.count('*')).select_from(classe).scalar()
    count=db.session.query(classe).count()
    response_object = {
        'success':True,
         'total':count
    }
    return response_object,200

def delete(params):
    classe_name=params.get('classe')
    table_name=classe_name.split('.')[1].upper()
    classe=str_to_class(classe_name)
    try:
        for item in params:
            if (item=='ids'):
                for l_id in params.get(item).split(','):
                    remove_file_from_directory(classe_name,classe,l_id) 
                    save_trace(params,f"Enregistrement(s) <b>{params.get(item)} supprimé(s)</b>", "SUPPRESSION "+table_name)
                             
        db.session.commit()
    except Exception as e:
        save_trace(params,f"Log Erreur de suppression {params.get(item)} <b> {str(e)}</b>", "SUPPRESSION "+table_name)
        return {'success': False}
    return {'success': True}


def remove_file_from_directory(classe_name,classe,item_to_delete):
    if(classe_name in ["ged.Document","gec.CourrierArrivee","gec.CourrierDepart","gec.PieceJointe","geb.PiecesJointe"]):  # si c'est la table document, on doit supprimer physique le document aussi
        if(classe_name=="ged.Document"):
            code="P3"
        elif (classe_name=="gec.CourrierArrivee" or classe_name=="gec.CourrierDepart"):
            code="P16"
            remove_user_instance_courrier(classe_name,item_to_delete)
        elif (classe_name=="gec.PieceJointe"):
            code="P18"
        elif (classe_name=="geb.PiecesJointe"):
            code="P24"
        try:
            url=db.session.query(classe).filter_by(id=item_to_delete).first().url
            cheminfichier=Parametre(code=code).get_valeur()+url
            if (os.path.isfile(cheminfichier)):
                os.remove(cheminfichier)
            
            db.session.query(classe).filter_by(id =  item_to_delete).delete()
        except Exception as e:
            return False
    elif(classe_name=="ged.Meuble"): # si le meuble ne contient aucun conteneur, on le supprime
        requete="SELECT * FROM ged_meuble M INNER JOIN ged_etagere E ON M.id=E.meuble_id INNER JOIN \
            ged_compartiment C ON E.id=C.etagere_id INNER JOIN ged_conteneur N ON C.id=N.compartiment_id WHERE M.id=:idmeuble"
        if(len(db.session.execute(text(requete),{'idmeuble':item_to_delete}).fetchall())==0):        
            db.session.query(classe).filter_by(id = item_to_delete ).delete()
    #pour les sous_type_document il faut décrémenté le totalElement du parent du sous type après suppression de l'enfant
    elif(classe_name=="ged.SousTypeDocument"):
        sous_type_document=db.session.query(SousTypeDocument).filter_by(id=item_to_delete).first()
        if(sous_type_document.sousTypeDocument_id!=None):
            sous_type_document_parent=sous_type_document.soustypedocument
            sous_type_document_parent.totalElements-=1
            save_changes(sous_type_document_parent)
        db.session.query(classe).filter_by(id = item_to_delete ).delete()
    # pour les previsions budgetaire
    elif(classe_name=="geb.PrevisionBudgetaire"):
        try:
            requete="DELETE FROM geb_ligne_prevision_budgetaire  WHERE previsionBudgetaire_id=:idprev"
            db.session.execute(text(requete),{'idprev':item_to_delete})  
            db.session.query(classe).filter_by(id = item_to_delete ).delete()
        except Exception as e:
            return False
    else:
        db.session.query(classe).filter_by(id = item_to_delete ).delete()
    return True

def remove_user_instance_courrier(classe_name,item_to_delete):
    if(classe_name=="gec.CourrierArrivee"):
        users_arrivee=db.session.query(Utilisateur).from_statement(text("SELECT * FROM \
        generic_utilisateur WHERE instanceCourrierArrivee LIKE '%-"+item_to_delete+"-%'" )).all()
        for user in users_arrivee:
            user.instanceCourrierArrivee=user.instanceCourrierArrivee.replace('-'+str(item_to_delete)+'-', '-')
            save_changes(user) 
    else:
        users_depart=db.session.query(Utilisateur).from_statement(text("SELECT * FROM \
        generic_utilisateur WHERE instanceCourrierDepart LIKE '%-"+item_to_delete+"-%'" )).all()
        for user in users_depart:
            user.instanceCourrierDepart=user.instanceCourrierDepart.replace('-'+str(item_to_delete)+'-', '-')
            save_changes(user)





def get_autres_elements(params):
    maitre_id=params.get("maitreId")
    la_table=params.get("maitre").split(".")[0]+"_"+str_to_snake_case(params.get("details"))[:-1]
    la_table_association=params.get("maitre").split(".")[0]+"_"+params.get("maitre").split(".")[1].lower()+"_"+params.get("details").lower()
    cle_etrangere=params.get("maitre").split(".")[1]+"_id"
    cle_primaire=params.get("details")[:-1]+"_id"
    classe_name=params.get("maitre").split(".")[0]+'.'+params.get("details")[:-1][0].upper()+params.get("details")[:-1][1:]
    classe=str_to_class(classe_name)
    classe_schema=GenericSchema(classe).add_schema().Schema(many=True)
    
    elements=db.session.query(classe).from_statement(text("SELECT * FROM "+la_table+"  \
    WHERE id NOT IN (SELECT "+cle_primaire+" FROM "+la_table_association+" WHERE "+cle_etrangere+"="+maitre_id+")")
    ).all()


    return jsonify(classe_schema.dump(elements))


def ajouter_ou_retirer_elements(params,action='add'):
    #on récupere les noms du maitre et de details du l'url
    maitre_id=params.get("maitreId")
    maitre_classe_name=params.get("maitre")
    maitre_table_name=maitre_classe_name.split('.')[1].upper()
    detail_classe_name=params.get("details")
    details_table_name=detail_classe_name.split('.')[1].upper()
    #on construit les classes de maitre et de détails
    maitre_classe=str_to_class(maitre_classe_name)
    detail_classe=str_to_class(detail_classe_name)
    #on récupére un objet maitre, il dispose deja d'une collection de détails à partir de relationship
    maitre_object=db.session.query(maitre_classe).filter_by(id=maitre_id).first()
    #on récupere les details, exple: droit_collection disponible dans le classe Droit
    details=getattr(maitre_object, detail_classe_name.split('.')[1].lower()+'_collection') 
    #on récupère les id de la collection
    details_item_ids=[]
    for item in details:
        details_item_ids.append(item.id)

    items_to_be_added_or_deleted=[]
    if params.get('detailsIds')!=None: #on récupere les ids de l'url à supprimer sinon on garde ceux de la collection
        items_to_be_added_or_deleted=params.get('detailsIds').split(',')
        items_to_be_added_or_deleted = [int(item) for item in items_to_be_added_or_deleted]
    else:
        items_to_be_added_or_deleted=details_item_ids  
    item_really_added_or_deleted=""  
    #à partir de la liste des ids on récupere les objet des la table détails qu'on veut ajouter ou supprimer
    for item in items_to_be_added_or_deleted:
        detail_object=db.session.query(detail_classe).filter_by(id=item).first()
        if detail_object:# on les ajoute ou les retranche de la collection
            if action=='add':
                details.append(detail_object)
                item_really_added_or_deleted+=str(item)+","
            else:
                if (detail_object in details):
                    details.remove(detail_object)
                    item_really_added_or_deleted+=str(item)+","
            
    if(action=='add'):
        save_trace(params,f"Ajout de {details_table_name} :<b>{item_really_added_or_deleted}</b> à {maitre_table_name}",\
        "AJOUT ASSOCIATION "+maitre_table_name+" et "+details_table_name)
    else:
        save_trace(params,f"Retrait de {details_table_name} :<b>{item_really_added_or_deleted}</b> à {maitre_table_name}",\
        "SUPPRESSION ASSOCIATION "+maitre_table_name+" et "+details_table_name)
    success=True
    try:# on met à jour le maitre dont la collection est details
        save_changes(maitre_object)
    except:
        success=False
   
    response_object = {
        'success': success
    }
    return response_object,200

def reset_element(params):
    return ajouter_ou_retirer_elements(params,action='delete')
 

def ajouter_elements(params):
    return ajouter_ou_retirer_elements(params)
  

def retirer_elements(params):
    return ajouter_ou_retirer_elements(params,action='delete')

def get_id_utilisateur(params):
    user = db.session.query(Utilisateur).filter_by(login=params.get("login")).first()
    if user and user.check_password(params.get("motDePasse")):
        return str(user.id)
    return "0"

#retourne les droits actuelles des utilisteurs dans un fichier excel
def retrieveDrois_profils_user():
    droits=db.session.query(Droit).order_by(Droit.module).all()
    SOURCE_FOLDER=Parametre(code="P19").get_valeur()
    nomsProfils=""
    nomsGroupes=[]
    lesGroupes=""
    nomsUsers=[]
    lesUsers=""
    libelle=[]
    application=[]
    description=[]
    for dr in droits:
        libelle.append(dr.libelle)
        application.append(dr.module)
        description.append(dr.description)
        profils=dr.profil_collection
        lesGroupes=""
        nomsProfils=""
        lesUsers=""
        for prof in profils:
            nomsProfils+=prof.nom+","
            groupes=prof.groupe_collection
            for group in groupes:
                lesGroupes+=group.nom+","
                users=group.utilisateur_collection
                for user in users:
                    if(user.nom+" "+user.prenoms+"," not in lesUsers):
                        lesUsers+=user.nom+" "+user.prenoms+","
        nomsUsers.append(lesUsers)
        nomsGroupes.append(lesGroupes)
    # dataframe with Name and Age columns
    df = pd.DataFrame({'APPLICATION':application,'LIBELLE': libelle, 'DESCRIPTIONS': description,'GROUPES':nomsGroupes,'UTILISATEURS':nomsUsers})
    df.to_excel(SOURCE_FOLDER+"output.xlsx")        


    return  {'success': True}

def sauvegarder_base_de_donnees(params,all):
    now=datetime.now()
    backup_dir = Parametre(code="P1").get_valeur()+now.strftime('%Y/%m')
    date_sauvegarde=now.strftime('%d/%m/%Y %H:%M:%S')
    if not os.path.isdir(backup_dir):#création du repertoire de chargement des fichiers s'il n'existe pas
        os.makedirs(backup_dir,0o777)
    try:
        if(all): # sauvegarde de toute la base de donnee
            filename =current_app.config["DATABASE_NAME"]+"_"+now.strftime('%d%m%Y_%H_%M_%S')
            
            os.popen("mysqldump -u %s -p%s -h %s --databases %s > %s.sql" % (current_app.config["DB_USERNAME"], current_app.config["DB_PASSWORD"], \
                current_app.config["DB_HOST"], current_app.config["DATABASE_NAME"],  backup_dir+"/"+filename))
            
        else: #sauvegarde de la table trace
            filename =current_app.config["DATABASE_NAME"]+"_Logs_"+now.strftime('%d%m%Y_%H_%M_%S')
            os.popen("mysql -u %s -p%s -h %s --database %s --execute='SELECT dateEnregistrement,par,heureEnregistrement,description,action_ FROM generic_trace'> %s.txt" % (current_app.config["DB_USERNAME"], current_app.config["DB_PASSWORD"], \
                current_app.config["DB_HOST"], current_app.config["DATABASE_NAME"],  backup_dir+"/"+filename))

        sauvegarde=Sauvegarde(chemin=backup_dir,nomFichier=filename,dateSauvegarde=date_sauvegarde)
        save_changes(sauvegarde)
        response_object = {
            'success': True
        }
    except Exception as e:
        save_trace(params,f"Erreur sauvegarde BD <b>{str(e)}</b>", "SAUVEGARDE BD")
        response_object = {
            'success': False,
            'msg':str(e)
        }
    return response_object,200

def save_trace(params,description,action): # permet d'enregistrer un élément dans la table trace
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


def generer_mot_aleatoir():# permet de générer un mot aléatoire de 8 caractere
  length = 8
  characters=list(string.ascii_letters + string.digits + "!@#$%^&*_-")
  random.shuffle(characters)
  password = []
  for i in range(length):
        password.append(random.choice(characters))
  random.shuffle(password)
  
  return "".join(password)

def str_to_snake_case(strg):
    return re.sub(r'(?<!^)(?=[A-Z])', '_', strg).lower()

def str_to_class( class_name):

    """Return a class instance from a string reference"""
    try:          
        module=('app.main.models.'+str_to_snake_case(class_name)).replace('_schema','').replace('._','.')
        cl=class_name.split('.')[1]
        module_ = importlib.import_module(module)
        
        try:
            class_ = getattr(module_, cl)
        except AttributeError:
            print('Classe inexistante')
    except ImportError:
        print('Module inexistant')
    return class_ or None
