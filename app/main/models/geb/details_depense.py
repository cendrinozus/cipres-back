from ... import Base,db


class DetailsDepense(Base):
    __tablename__ = "geb_details_depense"

    def __repr__(self):
        return "[ Depense ] '{}'".format(self.designation)
    
    def SumParDepenseLigneBudget(self,id_depense,id_ligne):
        LesDetaisDepense =db.session.query(DetailsDepense).filter_by(Depense_id=id_depense,LigneBudgetaire_id=id_ligne).all()
        sum=0
        if(LesDetaisDepense):
            for details in LesDetaisDepense:
                sum+=details.montant
        return sum
 
