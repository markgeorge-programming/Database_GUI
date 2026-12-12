# config.py
DB_DRIVER = "ODBC Driver 18 for SQL Server"  # use the name from step 2
DB_SERVER = r"--placeholder--\SQLEXPRESS"          # replace with server name
DB_NAME = "--placeholder--"                        # replace with your database name
DB_TRUSTED = True                            # True = Windows authentication
DB_USER = ""                                 # only needed if DB_TRUSTED is False 
DB_PASSWORD = ""                             # only needed if DB_TRUSTED is False
