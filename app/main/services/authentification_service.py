from datetime import datetime
import os
from ldap3 import Server, Connection, ALL, NTLM, ALL_ATTRIBUTES
from app.main.models.generic.trace import Trace
from app.main.models.generic.utilisateur import Utilisateur,db
from .authentification_liste_noire_service import save_token
from app.main.models.geb.budget import Budget 
#from sqlalchemy import and_,or_


class Auth:

    @staticmethod
    def login(data):

        try:
            user = db.session.query(Utilisateur).filter_by(login=data.get('login')).first()
            if user and user.check_password(data.get('motDePasse')):
                    
                return infosConnexion(data,user)        
            else:
                response_object = { 'success': False, 'message': 'login ou mot de passe erronés.' }
                return response_object
            
            """ # fetch the user data
            # on recupère l'utilisateur et on test si son mot de passe correspond
            login = data.get('login')
            pw=data.get('motDePasse')
            user = db.session.query(Utilisateur).filter_by(login=data.get('login')).first()
            # Configuration LDAP
            LDAP_SERVER = 'ldap://192.168.1.61:389'  # ex: 'ldap://192.168.1.1'
            LDAP_DOMAIN = 'LACIPRES'            # ex: 'CIPRES'
            BASE_DN = 'dc=lacipres,dc=org'           # adapter à votre structure
            user_dn = f"{LDAP_DOMAIN}\\{login}"  # Format DOMAIN\username
            server = Server(LDAP_SERVER, get_info=ALL)
            conn=None 

            try:
                
                
                conn = Connection(server, user=user_dn, password=pw, authentication=NTLM, auto_bind=True)
                #conn.search(BASE_DN, f'(sAMAccountName={user})', attributes=ALL_ATTRIBUTES)
               
                if conn.bind():
                    return infosConnexion(data,user)
                else:
                    if user and user.check_password(data.get('motDePasse')):
                    
                        return infosConnexion(data,user)        
                    else:
                        response_object = { 'success': False, 'message': 'login ou mot de passe erronés.' }
                        return response_object

            except Exception as e:
                print(e)
                response_object = {
                        'success': False,
                        'message': 'login ou mot de passe erronés.'
                    }
                return response_object """

        except Exception as e:
            print(e)
            response_object = {
                'success': False,
                'message': 'Réessayer'
            }

            
            return response_object

def infosConnexion(data,user):
    response_object = {}
    user.derniereConnection=datetime.now().strftime('%d/%m/%Y %H:%M:%S')
    if(data.get('exerciceBudgetaire')):
        budget=db.session.query(Budget).filter_by(annee=data.get('exerciceBudgetaire')).first()
        response_object = {
                'success': True,
                'id':user.id,
                'nom':user.nom,
                'prenoms':user.prenoms,
                'suspendu':user.suspendu,
                'motDePasse':user.motDePasse,
                'droits':user.droits('C'),
                'message': 'Authentification réussie.',
                'budgetId':budget.id,
                'entiteId':user.getEntite(),
                'budgetStatut':budget.statut,
                'planStrategique_id':budget.planStrategique_id,
                'exerciceBudgetaire':data.get('exerciceBudgetaire'),
                
            }
    elif  (data.get('etatFinancier')or data.get('exerciceBudgetaire')==""): 
        response_object = {
                'success': True,
                'id':user.id,
                'nom':user.nom,
                'prenoms':user.prenoms,
                'suspendu':user.suspendu,
                'motDePasse':user.motDePasse,
                'droits':user.droits('C'),
                'message': 'Authentification réussie.'
            }  
    else:
        totalMesCourrierDeparts=0
        totalMesCourrierArrivees=0
        if(user.instanceCourrierDepart!='-'):
            totalMesCourrierDeparts=len(user.instanceCourrierDepart.split('-'))-2
        if(user.instanceCourrierArrivee!='-'):
            totalMesCourrierArrivees=len(user.instanceCourrierArrivee.split('-'))-2
        
        response_object = {
                'success': True,
                'id':user.id,
                'nom':user.nom,
                'prenoms':user.prenoms,
                'civilite':user.civilite,
                'suspendu':user.suspendu,
                'motDePasse':user.motDePasse,
                'droits':user.droits('C'),
                'message': 'Authentification réussie.',
                'bureauId':user.posteEnregistrement_id,
                'totalMesCourrierDeparts':totalMesCourrierDeparts,
                'totalMesCourrierArrivees':totalMesCourrierArrivees
            }
        
    
    save_changes(user)
    save_trace(data,f"Connexion de l'utilisateur <b>{data.get('login')}</b>","CONNEXION UTILISATEUR")

    return response_object



    @staticmethod
    def logout(data):
        """ print("looooooooooooooooooooooooooooooooooooooooooooo")
        print(data) """
        if data:
            auth_token = data.split(" ")[1]
        else:
            auth_token = ''
        if auth_token:
            resp = Utilisateur.decode_auth_token(auth_token)
            if not isinstance(resp, str):
                # mark the token as blacklisted
                return save_token(token=auth_token)
            else:
                response_object = {
                    'success': False,
                    'message': resp
                }
                return response_object
        else:
            response_object = {
                'success': False,
                'message': 'Jeton d\'authentification non valide.'
            }
            return response_object
def save_trace(params,description,action):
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