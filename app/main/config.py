import os
basedir = os.path.abspath(os.path.dirname(__file__))
class Config(object):
    DEBUG = False
    SQLALCHEMY_TRACK_MODIFICATIONS = True
    SECRET_KEY=os.environ.get('SECRET_KEY')
    DB_USERNAME=os.environ.get('DB_USERNAME')
    DB_PASSWORD=os.environ.get('DB_PASSWORD')
    DB_HOST=os.environ.get('DB_HOST')
    DATABASE_NAME=os.environ.get('DATABASE_NAME')
    DB_PORT=os.environ.get('DB_PORT')
    SQLALCHEMY_DATABASE_URI = "mysql+pymysql://%s:%s@%s:%s/%s" % (DB_USERNAME, DB_PASSWORD, DB_HOST,DB_PORT, DATABASE_NAME)
    #SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:admin@localhost:3306/gedcipres'

    

class DevelopmentConfig(Config):
    DEBUG = False
    """SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:Monfutur21@localhost:3306/flask'
    SQLALCHEMY_BINDS='mysql+pymysql://root:Monfutur21@localhost:3306/flask'"""
    #ENV= 'development'#added 

class TestingConfig(Config):
    TESTING = True
    ENV= 'testing'
    #SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:Monfutur21@localhost:3306/flask'
    #SQLALCHEMY_BINDS='mysql+pymysql://root:Monfutur21@localhost:3306/flask'

class ProductionConfig(Config):
    ENV= 'production'
    #SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:Monfutur21@localhost:3306/flask'
    #SQLALCHEMY_BINDS='mysql+pymysql://root:Monfutur21@localhost:3306/flask'

#config = dict(
#    dev=DevelopmentConfig,
#    test=TestingConfig,
#    prod=ProductionConfig
#)

config = {
 'dev': DevelopmentConfig,
 'test': TestingConfig,
 'prod': ProductionConfig,
 'default': DevelopmentConfig
}

key = Config.SECRET_KEY