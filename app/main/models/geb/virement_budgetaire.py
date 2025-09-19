from ... import Base,db
from datetime import datetime
from app.main.models.geb.collectif_budgetaire import CollectifBudgetaire 

class 	VirementBudgetaire(Base):
    __tablename__ = "geb_virement_budgetaire"

    
    def __repr__(self):
        return "[ VirementBudgetaire ] '{}'".format(self.libelle)
 

    def get_modification(self,libelle,collectif):
        les_modifications=""
        if(libelle != self.libelle):
            les_modifications+= '<b>Libellé </b> : '+self.libelle+' -> '+libelle+'<br/>'
        if(collectif != int(self.collectif)):
            les_modifications+= '<b>Collectif </b> : '+str(self.collectif)+' -> '+str(collectif)+'<br/>'

        return les_modifications
    
    def canbeModified(self):
        if(self.statut in ["VALIDE","SOUMIS"]):
            return False
        return True
    
    def setMontantFinal(self, montantLigne):
        if(self.sens=="DEBIT"):
            self.montantFinal=float(montantLigne)-float(self.collectif)
        else:
            self.montantFinal=float(montantLigne)+float(self.collectif)

    
    def rejeterPropostionValidation(self,utilisateur):
        self.statut="REJETE"
        self.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Projet de Collectif Budgétaire rejeté '+\
        ' </font> par <font color="#256FBC">'+utilisateur.getNoms()+'</font>.<br/><br/>'
        le_collectif=db.session.query(CollectifBudgetaire).filter_by(virementBudgetaire_id=self.id).first()
        
        if le_collectif:
            save_changes(self)
            #ligne budgetaire
            le_collectif.statut="REJETE"
            le_collectif.montantFinal=le_collectif.lignebudgetaire.montantDefinitif
            if(le_collectif.sens=="CREDIT"):
                le_collectif.lignebudgetaire.montantDefinitif=le_collectif.lignebudgetaire.montantDefinitif- le_collectif.collectif
            else:
                le_collectif.lignebudgetaire.montantDefinitif=le_collectif.lignebudgetaire.montantDefinitif+ le_collectif.collectif
            save_changes(le_collectif)
            #pour le collectif de la ligne arrivee
            if(le_collectif.collectifBudgetaire2_id):
                collectif_arrive=db.session.query(CollectifBudgetaire).filter_by(id=le_collectif.collectifBudgetaire2_id).first()

                collectif_arrive.montantFinal=collectif_arrive.lignebudgetaire.montantDefinitif
                collectif_arrive.statut="REJETE"
                collectif_arrive.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Projet de Collectif Budgétaire rejeté '+\
                ' </font> par <font color="#256FBC">'+utilisateur.getNoms()+'</font>.<br/><br/>'
                #ligne budgetaire
                if(collectif_arrive.sens=="CREDIT"):
                    collectif_arrive.lignebudgetaire.montantDefinitif=collectif_arrive.lignebudgetaire.montantDefinitif- le_collectif.collectif
                else:
                    collectif_arrive.lignebudgetaire.montantDefinitif=collectif_arrive.lignebudgetaire.montantDefinitif+ le_collectif.collectif
                save_changes(collectif_arrive)


    def accepterPropostionValidation(self,utilisateur):
        self.statut="VALIDE"
        self.trace+='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Projet de Collectif Budgétaire validé '+\
        ' </font> par <font color="#256FBC">'+utilisateur.getNoms()+'</font>.<br/><br/>'
        le_collectif=db.session.query(CollectifBudgetaire).filter_by(virementBudgetaire_id=self.id).first()
        
        if le_collectif:
            save_changes(self)
            #ligne budgetaire
            le_collectif.statut="VALIDE"
            if(le_collectif.sens=="CREDIT"):
                le_collectif.lignebudgetaire.cumulCollectif+= le_collectif.collectif
            else:
                le_collectif.lignebudgetaire.cumulCollectif-= le_collectif.collectif
            save_changes(le_collectif)
            #pour le collectif de la ligne arrivee
            if(le_collectif.collectifBudgetaire2_id):
                collectif_arrive=db.session.query(CollectifBudgetaire).filter_by(id=le_collectif.collectifBudgetaire2_id).first()
                collectif_arrive.statut="VALIDE"
                collectif_arrive.trace='<b>- Le '+datetime.now().strftime('%d/%m/%Y %H:%M:%S')+'</b><font color="red"> Projet de Collectif Budgétaire validé '+\
                ' </font> par <font color="#256FBC">'+utilisateur.getNoms()+'</font>.<br/><br/>'
                #ligne budgetaire
                if(le_collectif.sens=="CREDIT"):
                    collectif_arrive.lignebudgetaire.cumulCollectif-= le_collectif.collectif
                else:
                    collectif_arrive.lignebudgetaire.cumulCollectif+= le_collectif.collectif
                save_changes(collectif_arrive) 




def save_changes(data):
    db.session.merge(data)
    db.session.commit()