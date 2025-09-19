import os
basedir = os.path.abspath(os.path.dirname(__file__))
class Config(object):
    DEBUG = False
    SQLALCHEMY_TRACK_MODIFICATIONS = True
    SECRET_KEY=os.environ.get('SECRET_KEY')
    DB_USERNAME=os.environ.get('DB_USERNAME')
    DB_PASSWORD=os.environ.get('DB_PASSWORD')
    DB_HOST=os.environ.get('DB_HOST')
    DB_PORT=os.environ.get('DB_PORT')
    DATABASE_NAME=os.environ.get('DATABASE_NAME')
    ROUTE_PREFIX=os.environ.get('ROUTE_PREFIX')
    SQLALCHEMY_DATABASE_URI = "mysql+pymysql://%s:%s@%s:%s/%s" % (DB_USERNAME, DB_PASSWORD, DB_HOST,DB_PORT, DATABASE_NAME)
    #SESSION_PERMANENT = False
    #SESSION_TYPE = "filesystem"


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    ENV= 'testing'


class ProductionConfig(Config):
    ENV= 'production'


config = {
 'dev': DevelopmentConfig,
 'test': TestingConfig,
 'prod': ProductionConfig,
 'default': DevelopmentConfig
}

key = Config.SECRET_KEY