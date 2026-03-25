from ... import Base,db
from app.main.models.geb.execution_plan_strategique import ExecutionPlanStrategique 
from app.main.models.geb.validation import Validation 
from sqlalchemy import text
from num2words import num2words
from app.main.models.generic.utilisateur import Utilisateur
""" from app.main.models.geb.programme_lignebudgetaires import ProgrammeLignebudgetaires """
from datetime import datetime


class Depense(Base):
    __tablename__ = "geb_depense"

    def __repr__(self):
        return "[ Depense ] '{}'".format(self.libelle)
 

    def canbeModified(self):
        if(self.statut in ["VALIDE","SOUMIS"]):
            return False
        return True
    
    def CalculMontant(self):
        #mise à jour montant de la depense par le montant details
        self.montant=0
        for details in self.detailsdepense_collection:
            self.montant+=details.montant
        self.montantEnLettre=num2words(self.montant,lang="fr").capitalize()

    
    def rejeterPropostionValidation(self,utilisateur):
        if(self.statut!="REJETE"):
            self.statut="REJETE"
            #self.se_id=None
            self.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Projet d\'engagement rejeté '+\
            ' </font> par <font color="#256FBC">'+utilisateur.getNoms()+'</font>.<br/><br/>'+ self.trace
            
            for engagement in self.engagement_collection:
                #ligne budgetaire
                engagement.lignebudgetaire.cumulEngagement-=engagement.montant
                engagement.lignebudgetaire.creditRestant=engagement.lignebudgetaire.montantDefinitif-engagement.lignebudgetaire.cumulEngagement
                #engagement
                engagement.cumulEngagement=engagement.lignebudgetaire.cumulEngagement
                engagement.creditRestant=engagement.lignebudgetaire.creditRestant 
                db.session.add(engagement)
            
               
            db.session.add(self)
            db.session.commit()

    
    def annuler(self,utilisateur,observations):
        
        if(self.statut!="ANNULE"):
            self.se_id=None
            self.csap_id=None
            self.agentAdministratif_id=None
            self.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Engagement annulé '+\
            ' </font> par <font color="#256FBC">'+utilisateur.getNoms()+'</font> pour motif :<br/>'+observations+' .<br/><br/>' + self.trace
                       
            #engagements
            if(self.statut in ["VALIDE","SOUMIS"]):#si la dépense est déja validée OU soumise 
                #plan strategique et activité des lignes budgetaire
                if(self.statut=="VALIDE"):#si la dépense est déja validée
                    
                    #activites ligne budgetaire (lignePlanStrategique= activite)
                    for detailsDepense in self.detailsdepense_collection:

                        #execution plan strategique == plan d'action */
                        planAction=db.session.query(ExecutionPlanStrategique).filter_by(id=detailsDepense.ExecutionPlanStrategique_id).first()
                        if(planAction): 
                            planAction.montantRealisation-=detailsDepense.montant
                            db.session.add(planAction)
                        #plan stratégique
                        if(planAction.ligneplanstrategique):
                            planAction.ligneplanstrategique.montantRealisation+=detailsDepense.montant

                        """ activiteLigneBudgetaire=db.session.query(LigneBudgetaireLigneplanaction).filter_by(lignePlanAction_id=detailsDepense.ExecutionPlanStrategique_id,ligneBudgetaire_id=detailsDepense.LigneBudgetaire_id).first()
                        #programmeLigneBudgetaire=db.session.query(ProgrammeLignebudgetaires).filter_by(programme_id=self.programme_id,ligneBudgetaire_id=detailsDepense.LigneBudgetaire_id).first()
                        if(activiteLigneBudgetaire): 
                            activiteLigneBudgetaire.montantExecution-=detailsDepense.montant
                            db.session.add(activiteLigneBudgetaire) """
                        """ if(programmeLigneBudgetaire):
                            programmeLigneBudgetaire.montantExecution+=detailsDepense.montant
                            db.session.add(programmeLigneBudgetaire) """

                for engagement in self.engagement_collection:
                    #ligne budgetaire
                    engagement.lignebudgetaire.cumulEngagement-=engagement.montant
                    engagement.lignebudgetaire.creditRestant=engagement.lignebudgetaire.montantDefinitif-engagement.lignebudgetaire.cumulEngagement
                    #engagement
                    engagement.cumulEngagement=engagement.lignebudgetaire.cumulEngagement
                    engagement.creditRestant=engagement.lignebudgetaire.creditRestant 
                    db.session.add(engagement)
          
            self.statut="ANNULE"           
            db.session.add(self)
            #suppression des validations sur la dépense
            for validation in self.validation_collection:
                db.session.query(Validation).filter_by(id =validation.id).delete()

            #on enlève des instances
            users=db.session.query(Utilisateur).from_statement(text("SELECT * FROM \
                generic_utilisateur WHERE instanceEngagement LIKE '%-"+str(self.id)+"-%'" )).all()
            for user in users:
                user.instanceEngagement=user.instanceEngagement.replace('-'+str(self.id)+'-', '-')
                db.session.add(user)
            
            try:
                db.session.commit()
            except Exception as e: 
                db.session.rollback()
                
        


    def accepterPropostionValidation(self,utilisateur):
        if(self.statut!="VALIDE"):
            #self.se_id=utilisateur.id
            laDate=datetime.now()
            self.trace='<b>- Le '+laDate.strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Projet d\' Engagement validé '+\
            ' </font> par <font color="#256FBC">'+utilisateur.getNoms()+'</font>.<br/><br/>'+ self.trace
            
            #activites ligne budgetaire (lignePlanStrategique= activite) et programme ligne budgetaire
            for detailsDepense in self.detailsdepense_collection:

                #execution plan strategique == plan d'action */
                planAction=db.session.query(ExecutionPlanStrategique).filter_by(id=detailsDepense.ExecutionPlanStrategique_id).first()
                if(planAction): 
                    planAction.montantRealisation+=detailsDepense.montant
                    db.session.add(planAction)
                #plan stratégique
                if(planAction.ligneplanstrategique):
                    planAction.ligneplanstrategique.montantRealisation+=detailsDepense.montant

                """ activiteLigneBudgetaire=db.session.query(LigneBudgetaireLigneplanaction).filter_by(lignePlanAction_id=detailsDepense.ExecutionPlanStrategique_id,ligneBudgetaire_id=detailsDepense.LigneBudgetaire_id).first()
                programmeLigneBudgetaire=db.session.query(ProgrammeLignebudgetaires).filter_by(programme_id=self.programme_id,ligneBudgetaire_id=detailsDepense.LigneBudgetaire_id).first()
                if(activiteLigneBudgetaire): 
                    activiteLigneBudgetaire.montantExecution+=detailsDepense.montant
                    db.session.add(activiteLigneBudgetaire) """
                """ if(programmeLigneBudgetaire):
                    print("ccccccccccccccccc")
                    programmeLigneBudgetaire.montantExecution+=detailsDepense.montant
                    db.session.add(programmeLigneBudgetaire) """
            #engagement
            for engagement in self.engagement_collection:
                engagement.cumulEngagement=engagement.lignebudgetaire.cumulEngagement
                engagement.creditRestant=engagement.lignebudgetaire.creditRestant 
                engagement.dateValidation=laDate
                db.session.add(engagement)
            
            self.statut="VALIDE"
            self.dateValidation=laDate
            db.session.add(self)

            db.session.commit()
       



def save_changes(data):
    db.session.merge(data)
    db.session.commit()