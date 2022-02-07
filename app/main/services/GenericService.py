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

from flask_alchemydumps.autoclean import BackupAutoClean
from flask_alchemydumps.backup import Backup
from flask_alchemydumps.confirm import Confirm
from flask_alchemydumps.database import AlchemyDumpsDatabase

from app.main import db,Base
from app.main import black_listed_params
from app.main.models.GenericSchema import GenericSchema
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
from app.main.models.generic.parametre import Parametre
from ..config import Config




def save_new(params):
    
    classe_name=params.get('classe')
    
    print("*******************")
    print(params)
    print("*******************")
   

    response_object = {'success': True}
    classe=str_to_class(classe_name)
    print(classe)
    classe_schema=GenericSchema(classe).add_schema().Schema(many=False)
    item =db.session.query(classe).filter_by(id=params.get('id')).first()
    new_instance = classe()
    for p in params:
        valeur=params.get(p)
        if(params.get(p)=='true'):
            valeur=1
        elif (params.get(p)=='false'):
            valeur=0
        setattr(new_instance,p,valeur)
    save_changes(new_instance)
    if (item):
        response_object = {'success': True}
    else:
        response_object = {'success': True,
        'data':classe_schema.dump(new_instance),
        'message': 'Enregistrement effectué avec succès.'}
    return response_object,200
    

def NomDeLaTable(param):
    tableSplite=param.split('.')
    return  tableSplite[0]+'_'+ tableSplite[1].lower()

def get_all(params):
    
    if (params.get('vue')):
        latable=params.get('vue')
    else:
        latable=str_to_snake_case(params.get('classe')).replace('.','')
    requette = "SELECT * FROM "+latable+" WHERE "
    for p in params:
        if(p not in black_listed_params):
            if("_id" in p or "Id" in p or p == "id"):
                requette += p + " = "+params.get(p)+" AND "
            else:
                requette += p + " LIKE '"+params.get(p)+"%' AND "
        if (p== "ids"):
            requette +=  " id IN ("+params.get(p)+") AND "
        
    requette+="1"
    if(params.get("lastRecords") and params.get("start")):  
        requette+=" ORDER BY id DESC LIMIT "+params.get("lastRecords")+" OFFSET "+params.get("start")
    elif (params.get("limit") and params.get("start")):   
        requette+=" LIMIT "+params.get("limit")+" OFFSET "+params.get("start")
    else:
        lalimite="10"
        ledebut="0"
        requette+=" LIMIT "+lalimite+" OFFSET "+ledebut
    
    requette=requette.replace("navrcf","%")
    results=[dict(ligne) for ligne in db.session.execute(requette)]
    return jsonify({"data":results,"total":len(results)})



def get_all2(params):
    if (params.get('vue')):
        classe_name=params.get('vue')
    else:
        classe_name=params.get('classe')
    classe=str_to_class(classe_name)
    classe_schema=GenericSchema(classe).add_schema().Schema(many=True)
    
    filters = []
    for p in params:
        if(p not in black_listed_params):
            if("_id" in p or "Id" in p or p == "id"):
                conditions = (getattr(classe, p) == params.get(p))

                filters.append(conditions)
            else:
                
                critere=params.get(p)
                search = "%{}%".format(critere)
                conditions = (getattr(classe, p).like(search))
                filters.append(conditions)
        if (p== "ids"):
            
            l=[int(item) for item in params.get(p).split(',')]
            conditions = (getattr(classe, 'id').in_(l))
            filters.append(conditions)
    query=db.session.query(classe).filter(*filters)

    lalimite="10"
    if (params.get("limit")):
        lalimite=params.get("limit")
    ledebut="0"
    if (params.get("start")):
        ledebut=params.get("start")

    items=query.offset(ledebut).limit(lalimite).all()
   
    response_object = {
        'success': True,
        'data':classe_schema.dump(items),
        'total':len(items)
    }
    return response_object,200

def retrieve_modules(userid):
    user=db.session.query(Utilisateur).filter_by(id=userid).first()
    if user :
        droits=user.droits('C')
        #on recupère les code_droit de l'utilisateur puis on récupere les menu correspondant à ce code dans la table menu
        menus=db.session.query( Menu.codeDroit,Menu.text_,Menu.ordre).filter(Menu.xtypeEcran== None).distinct()\
                        .filter(Menu.codeDroit.in_(list(droits))).order_by(Menu.ordre.asc()).all()
        menu_schema=GenericSchema(Menu).add_schema().Schema(many=True)
        result = []
        result.append({"text_":"GedCipres"})
        for module in menu_schema.dump(menus):
            module['expanded']=True
            cond="{}%".format(module['codeDroit']+'\_')
            m=db.session.query(Menu)\
                .filter(Menu.codeDroit.like(cond))\
                .filter(Menu.codeDroit.in_(list(droits)))\
                .order_by(Menu.ordre.asc())\
                .all()
            t=[]
            for item in m:
            
                print('mmmmmmmmmmmm')
                print(item.ordre+' '+item.text_)
                print('mmmmmmmmmmmmmmmmm')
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
    retrieve_modules(idUtilisateur)
    response_object = {
        'root':
            {
                'expanded':True,
                'children': retrieve_modules(idUtilisateur)

            }
    }
    return response_object,200

def get_elements(params):#get_maitre_details
    maitre_id=params.get("maitreId")
    classe_maitre_name=params.get("maitre").split(".")[0]+'.'+params.get("maitre").split(".")[1].capitalize()
    classe_details_name=params.get("maitre").split(".")[0]+'.'+params.get("details")[:-1].capitalize()
    details=params.get("details")[:-1]+"_collection"

    classe_maitre=str_to_class(classe_maitre_name)
    classe_details=str_to_class(classe_details_name)
    detailsSchema=GenericSchema(classe_details).add_schema().Schema(many=True)
   
    MonObjet=db.session.query(classe_maitre).filter_by(id=maitre_id).first()
    
    return jsonify(detailsSchema.dump(getattr(MonObjet,details)))


def get_element(params):#get_maitre_details
    id_hote=params.get("idHote")
    hote=params.get("hote")
    la_table_hote=hote.split(".")[0]+"_"+hote.split(".")[1]

    etrangere=params.get("etrangere")
    la_table_etrangere=etrangere.split(".")[0]+"_"+etrangere.split(".")[1]
    cle_primaire=etrangere.split(".")[1]+"_id"

    classe_name=etrangere
    classe=str_to_class(classe_name)
    classe_schema=GenericSchema(classe).add_schema().Schema(many=False)
    
    query="SELECT * FROM "+la_table_etrangere+"  WHERE \
    id IN (SELECT "+cle_primaire+" FROM "+la_table_hote+" WHERE id="+id_hote+")"

    elements=db.session.query(classe).from_statement(text(query)).first()
    return classe_schema.dump(elements)


def get_groupes_droit(params):#get_maitre_details
    id_droit=params.get("id")
    elements=db.session.query(Groupe).from_statement(text("SELECT DISTINCT g.* FROM generic_groupe g \
    JOIN generic_profil p ON g.profil_id=p.id \
    JOIN generic_profil_droits pd ON pd.Profil_id=p.id \
    JOIN generic_droit d ON pd.Droit_id=d.id  \
    WHERE d.id=:droitid")
    ).params(droitid=id_droit).all()
    groupe_schema=GenericSchema(Groupe).add_schema().Schema(many=True)

    return jsonify(groupe_schema.dump(elements))


def get_droits_utilisateur(params):#get_maitre_details
    userid=params.get("id")
    user=db.session.query(Utilisateur).filter_by(id=userid).first()
    if user :
        droits=user.droits('ALL')
        droisSchema=GenericSchema(Droit).add_schema().Schema(many=True)
        return jsonify(droisSchema.dump(droits))


def get_all_codes_droits():
    droits=db.session.query(Droit).all()
    return jsonify([it.code for it in droits])

def get_droits_groupe(params):
    id_groupe=params.get("id")
    droits=db.session.query(Groupe).filter_by(id=id_groupe).first().profil.droit_collection
    droit_schema=GenericSchema(Droit).add_schema().Schema(many=True)  
    return jsonify(droit_schema.dump(droits))

def get_total_count(params):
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

    classe=str_to_class(classe_name)

    for item in params:
        if(item=='id'):
            remove_file_from_directory(classe_name,classe,params.get("id"))
        elif (item=='ids'):
            for l_id in params.get(item).split(','):
                remove_file_from_directory(classe_name,classe,l_id)
                
    db.session.commit()
    response_object = {
        'success': True
    }
    return response_object,200


def remove_file_from_directory(classe_name,classe,item_to_delete):
    if(classe_name=="ged.Document"):  
        try:
            url=db.session.query(classe).filter_by(id=item_to_delete).first().url
            os.remove(Parametre(code="P3").GetValeur()+url)
            db.session.query(classe).filter_by(id =  item_to_delete).delete()
        except Exception as e:
            return False
    else:
        db.session.query(classe).filter_by(id = item_to_delete ).delete()
    return True

def get_autres_elements(params):
    maitre_id=params.get("maitreId")
    la_table=params.get("maitre").split(".")[0]+"_"+params.get("details")[:-1]
    la_table_association=params.get("maitre").split(".")[0]+"_"+params.get("maitre").split(".")[1].lower()+"_"+params.get("details")
    cle_etrangere=params.get("maitre").split(".")[1]+"_id"
    cle_primaire=params.get("details")[:-1]+"_id"
    classe_name=params.get("maitre").split(".")[0]+'.'+params.get("details")[:-1].capitalize()
    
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
    detail_classe_name=params.get("details")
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
    #à partir de la liste des ids on récupere les objet des la table détails qu'on veut ajouter ou supprimer
    for item in items_to_be_added_or_deleted:
        detail_object=db.session.query(detail_classe).filter_by(id=item).first()
        if detail_object:# on les ajoute ou les retranche de la collection
            if action=='add':
                details.append(detail_object)
            else:
                if (detail_object in details):
                    details.remove(detail_object)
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

def sauvegarder_base_de_donnees(params):
    i=1
    now=datetime.now()
    backup_dir = Parametre(code="P1").get_valeur()+now.strftime('%Y/%m')
    date_sauvegarde=now.strftime('%d/%m/%Y %H:%M:%S')
    if not os.path.isdir(backup_dir):#création du repertoire de chargement des fichiers s'il n'existe pas
        os.makedirs(backup_dir,0o666)
    try:
        files = os.listdir(backup_dir)
        l=[]
        for f in files:
            l.append(int(f.split('-')[-2]))
        l.sort()

        if len(l)>0:
            print(l)
            i=l[-1]+1
        dump_filename=now.strftime('%Y-%m-%d-'+str(i))+'-'+Config.DATABASE_NAME
        os.popen("mysqldump -h %s -P %s -u %s -p%s --routines --triggers %s > %s.sql" % (Config.DB_HOST,Config.DB_PORT,Config.DB_USERNAME,Config.DB_PASSWORD,Config.DATABASE_NAME,backup_dir+'/'+dump_filename))
        sauvegarde=Sauvegarde(chemin=backup_dir,nomFichier=dump_filename,dateSauvegarde=date_sauvegarde)
        save_changes(sauvegarde)
        response_object = {
            'success': True
        }
    except Exception as e:
        print(e)
        response_object = {
            'success': False,
            'msg':str(e)
        }
    return response_object,200


def save_changes(data):
    print('***********************ooooooooooooooooooooooo1')
    db.session.merge(data)
    print('***********************ooooooooooooooooooooooo2')
    print(data)
    print('***********************ooooooooooooooooooooooo3')
    db.session.commit()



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
