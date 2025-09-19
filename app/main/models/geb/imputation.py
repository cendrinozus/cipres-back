from ... import Base,db
from datetime import datetime
from sqlalchemy import text
from app.main.models.geb.ligne_budgetaire import LigneBudgetaire
from app.main.models.geb.facture import Facture
from app.main.models.generic.utilisateur import Utilisateur
from app.main.models.geb.validation import Validation 


class Imputation(Base):
    __tablename__ = "geb_imputation"

    def __repr__(self):
        return "[ Imputation ] '{}'".format(self.numeroEcriture)
 

    def canbeModified(self):
        if(self.statut in ["VALIDE","SOUMIS","COMPTA"]):
            return False
        return True
    
    def rejeterPropostionValidation(self,utilisateur):
        self.se_id=None
        self.statut="REJETE"
        self.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Projet d\'ordonnancement rejeté '+\
        ' </font> par <font color="#256FBC">'+utilisateur.getNoms()+'</font>.<br/><br/>'
        
        db.session.add(self)
        db.session.commit()
        


    def accepterPropostionValidation(self,utilisateur):
        self.se_id=utilisateur.id
        self.statut="VALIDE"
        self.dateOrdonnancement=datetime.now().strftime('%d/%m/%Y %H:%M:%S')
        self.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Projet d\'ordonnancement validé '+\
        ' </font> par <font color="#256FBC">'+utilisateur.getNoms()+'</font>.<br/><br/>'
        #on met à jour les compte à travers les engagements des factures
        self.cumulImputation=0
        for facture in self.facture_collection:
            #facture
            #calcul du taux de l'imputation
            taux=facture.montant/facture.depense.montant
            for engagement in facture.depense.engagement_collection:          
                if(engagement.solde==0):
                    engagement.lignebudgetaire.totalDepenseRealisee+=engagement.montant*taux
                    engagement.lignebudgetaire.montantReel=engagement.lignebudgetaire.montantDefinitif-engagement.lignebudgetaire.totalDepenseRealisee
                    engagement.lignebudgetaire.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Engagement  '+engagement.reference+' réalisé '+\
                    ' </font> pour :  <font color="#256FBC">'+facture.libelle+'</font>.<br/><br/>'
                    self.cumulImputation+=engagement.cumulImputation
                    if(engagement.cumulImputation>=engagement.montant):
                        engagement.solde=1 
                db.session.add(engagement)

            if(facture.depense.statut!="REALISE"):
                facture.depense.cumulImputation+=facture.montant
                if(facture.depense.cumulImputation>=facture.depense.montant):
                    facture.depense.statut="REALISE"
                
 
            db.session.add(facture)
        db.session.add(self)
        #on met à jour le compte credité
        """ ligneCredit=db.session.query(LigneBudgetaire).filter_by(code=self.compteCredit,budget_id=self.budget_id).first()
        
        if(ligneCredit):
            ligneCredit.montantDefinitif+=self.montant
            ligneCredit.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Crédit de  '+str(self.montant)+' FCFA'+\
            ' </font> pour Imputation n°  <font color="#256FBC">'+self.numeroEcriture+'</font>.<br/><br/>'
            db.session.add(ligneCredit) """
        db.session.commit()

        
    def annuler(self,utilisateur,observations):
            if(self.statut!="ANNULE"):
                self.se_id=None
                self.chefComptable_id=None
                self.comptable_id=None
                self.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Ordonnancement annulé '+\
                ' </font> par <font color="#256FBC">'+utilisateur.getNoms()+'</font> pour motif :<br/>'+observations+' .<br/><br/>'
                self.montant=0
                self.statut="ANNULE" 
                self.montantEnLettre="" 
                self.cumulImputation=0
                #pour toute facture, on soustrait son montant de l'imputation
                for facture in self.facture_collection:
                    #les engagenemtnt ainsi que leur ligne    
                    for engagement in facture.depense.engagement_collection:   
                        engagement.solde=0
                        taux=facture.montant/facture.depense.montant
                        engagement.cumulImputation-=engagement.montant*taux
                        if(self.statut=="VALIDE"):
                            engagement.lignebudgetaire.totalDepenseRealisee-=engagement.cumulImputation
                            engagement.lignebudgetaire.montantReel=engagement.lignebudgetaire.montantDefinitif-engagement.lignebudgetaire.totalDepenseRealisee
                            engagement.lignebudgetaire.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Ordonnancement  '+self.numeroOrdonnancement+' annulé '+\
                            ' </font> pour :  <font color="#256FBC">'+facture.libelle+'</font>.<br/><br/>'
                            if(facture.depense.statut=="REALISE"):
                                facture.depense.statut="VALIDE"
                                facture.depense.cumulImputation-=facture.montant
            
                        db.session.add(engagement)

                    db.session.add(facture)
                db.session.commit()    
                
                #on supprime les factures
                db.session.query(Facture).filter_by(imputation_id =self.id).delete()         
                db.session.add(self)
                
                #suppression des validations
                for validation in self.validation_collection:
                    db.session.query(Validation).filter_by(id =validation.id).delete()
                #on enlève des instances
                users_ordonnancement=db.session.query(Utilisateur).from_statement(text("SELECT * FROM \
                    generic_utilisateur WHERE instanceOrdonnancement LIKE '%-"+str(self.id)+"-%'" )).all()
                for user in users_ordonnancement:
                    user.instanceOrdonnancement=user.instanceOrdonnancement.replace('-'+str(self.id)+'-', '-')
                    db.session.add(user)

                try:
                    db.session.commit()
                except Exception as e: 
                    db.session.rollback()
       



def save_changes(data):
    db.session.merge(data)
    db.session.commit()