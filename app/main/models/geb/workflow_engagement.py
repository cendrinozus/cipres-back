from ... import db
from datetime import datetime
from sqlalchemy import text
from app.main.models.generic.utilisateur import Utilisateur
from app.main.models.generic.groupe import Groupe
from app.main.models.generic.parametre import Parametre

class WorkflowEngagement():
    niveaux=None

    def __init__(self,nom=None):
        self.nom=nom
        self.niveaux=Parametre(code="P33").get_valeur().split("-")

    
    def __repr__(self):
        return "[ WorkflowEngagement ] '{}'".format(self.nom)
    
    
    


    def AvancerWorkFlow(self,l_utilisateur,engagement):
        if(l_utilisateur.fonction.code in self.niveaux):
            positionActuelleUser=self.niveaux.index(l_utilisateur.fonction.code)
            if positionActuelleUser>=0:
                if (positionActuelleUser+1<len(self.niveaux)):
                    groupeValidateur=db.session.query(Groupe).filter_by(code=Parametre(code="P21").get_valeur()).first()
                    #si l'engagement est déja validé, on avance le workflow à la dernière position
                    if(engagement.statut=="VALIDE"):
                        engagement.position=len(self.niveaux)-1
                        db.session.add(engagement)
                    else:
                        for utilisateur in groupeValidateur.utilisateur_collection:
                            #assignation de l'instance à l'utilisateur à la position n+1 du workflow
                            if(utilisateur.fonction.code==self.niveaux[positionActuelleUser+1]):
                                if('-'+str(engagement.id)+'-' not in  utilisateur.instanceEngagement):
                                    utilisateur.instanceEngagement+=str(engagement.id)+"-"
                                    engagement.position=positionActuelleUser+1
                                    engagement.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b> Projet d\'engagement transféré à '+\
                                    ' <font color="#256FBC">'+utilisateur.getNoms()+'</font> par <font color="red">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'+engagement.trace
                                    db.session.add(engagement)
                                    db.session.add(utilisateur)
                                    #On retire l'instance à l'utilisateur actuel
                                    l_utilisateur.instanceEngagement=l_utilisateur.instanceEngagement.replace('-'+str(engagement.id)+'-', '-')
                                    db.session.add(l_utilisateur)
                try:
                    db.session.commit()
                except Exception as e:
                    db.session.rollback()

    def PositionsUtilisateur(self,l_utilisateur):
        
        return [i for i, v in enumerate(self.niveaux) if v == l_utilisateur.fonction.code]
            


    def ReculerWorkFlow(self,l_utilisateur,engagement,motif):
        if(l_utilisateur.fonction.code in self.niveaux):
            positionActuelleUser=self.niveaux.index(l_utilisateur.fonction.code)
            if positionActuelleUser>=0:
                if (positionActuelleUser-1>=0):
                    groupeValidateur=db.session.query(Groupe).filter_by(code=Parametre(code="P21").get_valeur()).first()
                    for utilisateur in groupeValidateur.utilisateur_collection:
                        #assignation de l'instance à l'utilisateur à la position n-1 du workflow
                        if(utilisateur.fonction.code==self.niveaux[positionActuelleUser-1]):
                            if('-'+str(engagement.id)+'-' not in  utilisateur.instanceEngagement):
                                utilisateur.instanceEngagement+=str(engagement.id)+"-"
                                engagement.position=positionActuelleUser-1
                                engagement.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b> Projet d\'engagement transféré à '+\
                                ' <font color="#256FBC">'+utilisateur.getNoms()+'</font> par <font color="red">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'+ engagement.trace
                                engagement.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b> Projet d\'engagement rejeté '+\
                                ' par <font color="red">'+l_utilisateur.getNoms()+'</font> pour motif : <br/><font color="#256FBC">'+motif+'</font>.<br/><br/>' + engagement.trace
                                
                                db.session.add(engagement)
                                db.session.add(utilisateur)
                                #On retire l'instance à l'utilisateur actuel
                                l_utilisateur.instanceEngagement=l_utilisateur.instanceEngagement.replace('-'+str(engagement.id)+'-', '-')
                                db.session.add(l_utilisateur)
                    try:
                        db.session.commit()
                    except Exception as e:
                        db.session.rollback()
            
        
    #permet d'envoyer l'engagement à l'instance de la dernière personne du workflow sans influencer la position de l'engagement    
    def EnvoyerInstanceLastWorkFlow(self,l_utilisateur,engagement):
        if(l_utilisateur.fonction.code in self.niveaux):
            groupeValidateur=db.session.query(Groupe).filter_by(code=Parametre(code="P21").get_valeur()).first()
            for utilisateur in groupeValidateur.utilisateur_collection:
                #assignation de l'instance à l'utilisateur à la dernière position  du workflow
                if(utilisateur.fonction.code==self.niveaux[-1]):
                    if('-'+str(engagement.id)+'-' not in  utilisateur.instanceEngagement):
                        utilisateur.instanceEngagement+=str(engagement.id)+"-"
                        engagement.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b> Projet d\'engagement transféré à '+\
                        ' <font color="#256FBC">'+utilisateur.getNoms()+'</font> par <font color="red">'+l_utilisateur.getNoms()+'</font>.<br/><br/>'
                        db.session.add(engagement)
                        db.session.add(utilisateur)
                        #On retire l'instance à l'utilisateur actuel
                        l_utilisateur.instanceEngagement=l_utilisateur.instanceEngagement.replace('-'+str(engagement.id)+'-', '-')
                        db.session.add(l_utilisateur)
                try:
                    db.session.commit()
                except Exception as e:
                    db.session.rollback()
   
        
 
