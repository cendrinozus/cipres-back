from ... import db
from sqlalchemy import text
from app.main.models.generic.utilisateur import Utilisateur
from app.main.models.generic.groupe import Groupe
from app.main.models.generic.parametre import Parametre

class WorkflowOrdonnancement():
    niveaux=None

    def __init__(self,nom=None,code=None):
        self.nom=nom
        self.niveaux=Parametre(code=code).get_valeur().split("-")

    
    def __repr__(self):
        return "[ WorkflowOrdonnancement ] '{}'".format(self.nom)
    
    
    def AvancerWorkFlow(self,l_utilisateur,ordonnancement):
        positionActuelleUser=self.niveaux.index(l_utilisateur.fonction.code)
        if positionActuelleUser:
            if (positionActuelleUser+1<len(self.niveaux)):
                groupeValidateur=db.session.query(Groupe).filter_by(code=Parametre(code="P23").get_valeur()).first()
                for utilisateur in groupeValidateur.utilisateur_collection:
                    #assignation de l'instance à l'utilisateur à la position n+1 du workflow
                    if(utilisateur.fonction.code==self.niveaux[positionActuelleUser+1]):
                        if('-'+str(ordonnancement.id)+'-' not in  utilisateur.instanceOrdonnancement):
                            utilisateur.instanceOrdonnancement+=str(ordonnancement.id)+"-"
                            db.session.add(utilisateur)
            #On retire l'instance à l'utilisateur actuel
            l_utilisateur.instanceOrdonnancement=l_utilisateur.instanceOrdonnancement.replace('-'+str(ordonnancement.id)+'-', '-')
            db.session.add(l_utilisateur)
            try:
                db.session.commit()
            except Exception as e:
                db.session.rollback()


    def ReculerWorkFlow(self,l_utilisateur,ordonnancement):
        positionActuelleUser=self.niveaux.index(l_utilisateur.fonction.code)
        if positionActuelleUser:
            if (positionActuelleUser-1>=0):
                groupeValidateur=db.session.query(Groupe).filter_by(code=Parametre(code="P23").get_valeur()).first()
                for utilisateur in groupeValidateur.utilisateur_collection:
                    #assignation de l'instance à l'utilisateur à la position n+1 du workflow
                    if(utilisateur.fonction.code==self.niveaux[positionActuelleUser-1]):
                        if('-'+str(ordonnancement.id)+'-' not in  utilisateur.instanceOrdonnancement):
                            utilisateur.instanceOrdonnancement+=str(ordonnancement.id)+"-"
                            db.session.add(utilisateur)
                #On retire l'instance à l'utilisateur actuel
                l_utilisateur.instanceOrdonnancement=l_utilisateur.instanceOrdonnancement.replace('-'+str(ordonnancement.id)+'-', '-')
                db.session.add(l_utilisateur)
                try:
                    db.session.commit()
                except Exception as e:
                    db.session.rollback()
            
        
        
    
   
        
 
