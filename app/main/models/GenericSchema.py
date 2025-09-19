#cette classe prend en parametre une autre classe et retourne une sérialisation des objets de cette dernière sous forme Json
from app.main import ma

class GenericSchema:
    def __init__(self,cls):
        self.cls=cls

    def add_schema(self):
        class Schema(ma.SQLAlchemyAutoSchema):
            class Meta:
                model = self.cls
                #load_instance = True
                #include_relationships = True
        self.cls.Schema = Schema
        return self.cls
    



        
        
        