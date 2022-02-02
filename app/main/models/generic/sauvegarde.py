from ... import db,ma, flask_bcrypt
from .groupe import Groupe
from .droit import Droit

class Sauvegarde(db.Model):
    """ Modèle Sauvegarde """
    __tablename__ = "generic_sauvegarde"

    id=db.Column(db.Integer,nullable=False,primary_key=True, autoincrement=True)
    chemin=db.Column(db.String(200),nullable=True)
    nomFichier=db.Column(db.String(50),nullable=True)
    dateSauvegarde=db.Column(db.String(20),nullable=True)


    def __repr__(self):
        return "<Sauvegarde '{}'>".format(self.nom)

class SauvegardeSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = Sauvegarde