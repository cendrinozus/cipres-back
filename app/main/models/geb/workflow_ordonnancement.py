from ... import db
from datetime import datetime
from sqlalchemy import text
from app.main.models.generic.utilisateur import Utilisateur
from app.main.models.generic.groupe import Groupe
from app.main.models.generic.parametre import Parametre

class WorkflowOrdonnancement():
    niveaux=None

    def __init__(self,nom=None):
        self.nom=nom
        self.niveaux=Parametre(code="P32").get_valeur().split("-")

    
    def __repr__(self):
        return "[ WorkflowOrdonnancement ] '{}'".format(self.nom)
    
    
    def PositionsUtilisateur(self,l_utilisateur):
        
        return [i for i, v in enumerate(self.niveaux) if v == l_utilisateur.fonction.code]


    def AvancerWorkFlow(self,l_utilisateur,ordonnancement):
        if(l_utilisateur.fonction.code in self.niveaux):
            positionActuelleUser=self.niveaux.index(l_utilisateur.fonction.code)
            if positionActuelleUser>=0:
                if (positionActuelleUser+1<len(self.niveaux)):
                    groupeValidateur=db.session.query(Groupe).filter_by(code=Parametre(code="P23").get_valeur()).first()
                    for utilisateur in groupeValidateur.utilisateur_collection:
                        #assignation de l'instance à l'utilisateur à la position n+1 du workflow
                        if(utilisateur.fonction.code==self.niveaux[positionActuelleUser+1]):
                            if('-'+str(ordonnancement.id)+'-' not in  utilisateur.instanceOrdonnancement):
                                utilisateur.instanceOrdonnancement+=str(ordonnancement.id)+"-"
                                ordonnancement.position=positionActuelleUser+1
                                ordonnancement.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b> Projet d\'ordonnancement transféré à '+\
                                ' <font color="#256FBC">'+utilisateur.getNoms()+'</font> par <font color="red">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'+ ordonnancement.trace
                                db.session.add(ordonnancement)
                                db.session.add(utilisateur)
                                #On retire l'instance à l'utilisateur actuel
                                l_utilisateur.instanceOrdonnancement=l_utilisateur.instanceOrdonnancement.replace('-'+str(ordonnancement.id)+'-', '-')
                                db.session.add(l_utilisateur)
                try:
                    db.session.commit()
                except Exception as e:
                    db.session.rollback()


    def ReculerWorkFlow(self,l_utilisateur,ordonnancement,motif):
        if(l_utilisateur.fonction.code in self.niveaux):
            positionActuelleUser=self.niveaux.index(l_utilisateur.fonction.code)
            if positionActuelleUser>=0:
                if (positionActuelleUser-1>=0):
                    groupeValidateur=db.session.query(Groupe).filter_by(code=Parametre(code="P23").get_valeur()).first()
                    for utilisateur in groupeValidateur.utilisateur_collection:
                        #assignation de l'instance à l'utilisateur à la position n-1 du workflow
                        if(utilisateur.fonction.code==self.niveaux[positionActuelleUser-1]):
                            if('-'+str(ordonnancement.id)+'-' not in  utilisateur.instanceOrdonnancement):
                                utilisateur.instanceOrdonnancement+=str(ordonnancement.id)+"-"
                                ordonnancement.position=positionActuelleUser-1
                               
                                ordonnancement.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b> Projet d\'ordonnancement transféré à '+\
                                ' <font color="#256FBC">'+utilisateur.getNoms()+'</font> par <font color="red">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'+ ordonnancement.trace
                                ordonnancement.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b> Projet d\'ordonnancement rejeté '+\
                                ' par <font color="red">'+l_utilisateur.getNoms()+'</font> pour motif : <br/><font color="#256FBC">'+motif+'</font>.<br/><br/>' + ordonnancement.trace
                                db.session.add(ordonnancement)
                                db.session.add(utilisateur)
                                #On retire l'instance à l'utilisateur actuel
                                l_utilisateur.instanceOrdonnancement=l_utilisateur.instanceOrdonnancement.replace('-'+str(ordonnancement.id)+'-', '-')
                                db.session.add(l_utilisateur)
                    try:
                        db.session.commit()
                    except Exception as e:
                        db.session.rollback()
            
        
        
    
   
        
 
