import pymysql as mycon
import base64
import os  
from django.conf import settings  
from datetime import datetime
from django.core.files.storage import FileSystemStorage
import requests

import re

from . import GMailer

def connect():
    try:
        con = mycon.connect(
            host='mysql-d34a0d9-ai-55ab.b.aivencloud.com',
            user='avnadmin',
            password='AVNS_GMEIft7IZU5TV79CHkQ',
            database='defaultdb',
            port=20818,
            ssl_disabled=False,   # Required for Aiven
            ssl_verify_cert=False # Disable verify if you don’t have certs
        )
        print(" MySQL connection established")
        return con
    except mycon.Error as e:
        print(" MySQL connection failed:", e)
        return None 

# =====================================================
# CREATE TABLES
# =====================================================

def create_tables():

    con = connect()
    cursor = None
    if con is None:
        return

    try:

        cursor = con.cursor()

        # User Holdings Table

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_holdings (

                id INT AUTO_INCREMENT PRIMARY KEY,

                userid VARCHAR(100),

                company VARCHAR(150),

                symbol VARCHAR(30),

                quantity INT,

                purchase_price FLOAT,

                purchase_date DATE

            )
        """)

        # Financial News Table

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS financial_news (

                id INT AUTO_INCREMENT PRIMARY KEY,

                company VARCHAR(150),

                symbol VARCHAR(30),

                title TEXT,

                description TEXT,

                url TEXT,

                published_at DATETIME,

                sentiment VARCHAR(20),

                sentiment_score FLOAT

            )
        """)

        con.commit()

        print("Tables created successfully")

    except mycon.Error as e:

        print("Table creation failed:", e)

    finally:

        cursor.close()

        con.close()


# =====================================================
# ADD USER HOLDING
# =====================================================

def add_holding(
    userid,
    company,
    symbol,
    quantity,
    purchase_price,
    purchase_date
):

    con = connect()
    cursor = None
    if con is None:
        return False
    print("in add holding")
    try:

        cursor = con.cursor()

        query = """
            INSERT INTO user_holdings
            (
                userid,
                company,
                symbol,
                quantity,
                purchase_price,
                purchase_date
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """

        values = (
            userid,
            company,
            symbol,
            quantity,
            purchase_price,
            purchase_date
        )

        cursor.execute(
            query,
            values
        )

        con.commit()

        return True

    except mycon.Error as e:

        print("Error adding holding:", e)

        return False

    finally:

        cursor.close()

        con.close()


# =====================================================
# GET USER HOLDING
# =====================================================
def get_user_holdings(userid):

    con = connect()
    cursor = None

    if con is None:
        return []

    try:

        cursor = con.cursor()

        query = """
            SELECT
                id,
                userid,
                company,
                symbol,
                quantity,
                purchase_price,
                purchase_date
            FROM user_holdings
            WHERE userid = %s
            ORDER BY purchase_date DESC, id DESC
        """

        cursor.execute(query, (userid,))

        rows = cursor.fetchall()

        return rows

    except mycon.Error as e:

        print("Error getting holdings:", e)

        return []

    finally:

        if cursor is not None:
            cursor.close()

        if con is not None:
            con.close()


def get_user_holding_comp(
    userid,
    symbol
):
    cursor = None
    con = connect()

    if con is None:
        return None

    try:

        cursor = con.cursor()

        query = """
            SELECT
                SUM(quantity) AS quantity,
                SUM(
                    quantity * purchase_price
                ) AS investment
            FROM user_holdings
            WHERE userid = %s
            AND symbol = %s
        """
        print(query)
        cursor.execute(
            query,
            (
                userid,
                symbol
            )
        )
        print(userid)
        print(symbol)
        result = cursor.fetchone()
        print(result)
        if result is None or result[0] is None:
            return None
        return result

    except mycon.Error as e:

        print("Error getting holding:", e)

        return None

     

# =====================================================
# GET USER AVERAGE PURCHASE PRICE
# =====================================================

def get_average_purchase_price(
    userid,
    symbol
):

    con = connect()
    cursor = None
    if con is None:
        return 0

    try:

        cursor = con.cursor()

        query = """
            SELECT
                SUM(
                    quantity * purchase_price
                ) /
                SUM(quantity)
            FROM user_holdings
            WHERE userid = %s
            AND symbol = %s
        """

        cursor.execute(
            query,
            (
                userid,
                symbol
            )
        )

        result = cursor.fetchone()

        if result and result[0]:

            return float(result[0])

        return 0

    except mycon.Error as e:

        print(
            "Error getting average price:",
            e
        )

        return 0

    finally:

        cursor.close()

        con.close()


# =====================================================
# ADD FINANCIAL NEWS
# =====================================================

def add_news(
    company,
    symbol,
    title,
    description,
    url,
    published_at,
    sentiment,
    sentiment_score
):

    con = connect()
    cursor = None
    if con is None:
        return False

    try:

        cursor = con.cursor()

        query = """
            INSERT INTO financial_news
            (
                company,
                symbol,
                title,
                description,
                url,
                published_at,
                sentiment,
                sentiment_score
            )
            VALUES
            (%s, %s, %s, %s, %s, %s, %s, %s)
        """

        values = (
            company,
            symbol,
            title,
            description,
            url,
            published_at,
            sentiment,
            sentiment_score
        )

        cursor.execute(
            query,
            values
        )

        con.commit()

        return True

    except mycon.Error as e:

        print("Error adding news:", e)

        return False

    finally:

        cursor.close()

        con.close()


# =====================================================
# GET NEWS
# =====================================================

def get_news(
    symbol,
    days=7
):

    con = connect()
    cursor=None
    if con is None:
        return []

    try:

        cursor = con.cursor()

        query = """
            SELECT *
            FROM financial_news
            WHERE symbol = %s
            AND published_at >=
                DATE_SUB(
                    NOW(),
                    INTERVAL %s DAY
                )
            ORDER BY published_at DESC
        """

        cursor.execute(
            query,
            (
                symbol,
                days
            )
        )

        return cursor.fetchall()

    except mycon.Error as e:

        print("Error getting news:", e)

        return []

    finally:

        #cursor.close()

        con.close()
 

def checkUserid(userid="NA"):
    conn = connect()
    #integrated security 
    cursor = conn.cursor() 
    cursor.execute("select userid from users where userid='"+userid.strip()+"';")
    uid="NA"
    for row in cursor: 
        uid=row[0]
        print(uid)
    conn.close()
    return uid 
def getUsers():
    conn = connect()
    #integrated security 
    cursor = conn.cursor() 
    cursor.execute('select userName,mobile,email,addr,profession,state,city from userdetails;')
    data=cursor.fetchall()
    conn.close()
    return data
def getCities(state="NA"):
    conn = connect()
    #integrated security 
    cursor = conn.cursor() 
    print("in cities")
    cursor.execute("select city from cities where state='"+state+"'")
    data=cursor.fetchall()
    conn.close()
    return data
def getStates():
    try:
        print("in getstates")
        conn = connect()
        #integrated security 
        print("in getstates")
        cursor = conn.cursor() 
        cursor.execute('select state from statemaster;')
        data=cursor.fetchall()
        conn.close()
        return data
    except Exception as e:
        print("DB Error:", e)
def handle_uploaded_file(f,docid,key,title="nA",desc="NA"):
    nm,ext=os.path.basename(f.name).split('.')
    print("nm="+nm+" "+ext)
    with open('../blood_connect_app/static/Uploads/temp/'+str(docid)+"."+ext, 'wb+') as destination:  
        for chunk in f.chunks():  
            destination.write(chunk) 
    uploaded_file_path='../blood_connect_app/static/Uploads/temp/'+str(docid)+"."+ext
    data=TextExtractionFromPDF.docToText(uploaded_file_path)
            #data="hi how are you"
            #print("path="+uploaded_file_path)
    data1=TextPreProcessing.removeSpaces(data.strip())
            #print(data1.strip())
    filename=str(docid)+"."+ext
    docidtuple=DBOperations.insertFileData(data1.strip(),filename,title,desc,"NA")
    #docid = functools.reduce(lambda sub, ele: sub * 10 + ele, docidtuple) 
            #print(docToText(uploaded_file_path))
    keywords=KeywordsFinder.test(data1.strip(),docid1=docid) 
            #print("document id=")
            #print(docid)
        #print(keywords)
    DBOperations.insertKeywords(keywords)
        #enckeywords(docid)
    DBOperations.updateKeyw("na",docid)
    ECC.encrypt('../yoga_pose_detection_webapp/static/Uploads/temp/'+str(docid)+"."+ext,'../searchable_cloud_enc/static/Uploads/'+str(docid)+"."+ext,key)
    return str(docid)+"."+ext; 
def handle_uploaded_file2(f,userid):
    nm,ext=os.path.basename(f.name).split('.') 
    print("nm="+nm+" "+ext)
    with open('../blood_connect_app/static/Photos/'+userid+"."+ext, 'wb+') as destination:  
        for chunk in f.chunks():  
            destination.write(chunk) 
     
    return userid+"."+ext; 

def handle_uploaded_file4(f,userid):
    nm,ext=os.path.basename(f.name).split('.')
    id=getMaxIdCouponReq()
    print("nm="+nm+" "+ext)
    with open('../blood_connect_app/static/BDProof/'+str(id)+"."+ext, 'wb+') as destination:  
        for chunk in f.chunks():  
            destination.write(chunk) 
     
    return str(id)+"."+ext; 
def handle_uploaded_file5(f,cid,userid):
    nm,ext=os.path.basename(f.name).split('.') 
    print("nm="+nm+" "+ext)
    with open('../blood_connect_app/static/Contributions/'+str(cid)+"-"+userid+"."+ext, 'wb+') as destination:  
        for chunk in f.chunks():  
            destination.write(chunk) 
     
    return str(cid)+"-"+userid+"."+ext; 
def handle_uploaded_file3(f,userid):
    nm,ext=os.path.basename(f.name).split('.')
    print("nm="+nm+" "+ext)
    id=DBOperations.getMaxId_Postures()
    try:
        os.mkdir("../blood_connect_app/static/Photos/"+userid+"/")
    except Exception:
        print("directory exist")
    with open('../blood_connect_app/static/Photos/'+userid+"/"+str(id)+"."+ext, 'wb+') as destination:  
        for chunk in f.chunks():  
            destination.write(chunk) 
     
    return str(id)+"."+ext; 

def convertFromBase64_Img(base64_message='NA',userid="NA") :
    try:
        os.mkdir("../yoga_pose_detection_webapp/static/Photos/"+userid+"/")
    except Exception:
        print("directory exist")
    id=DBOperations.getMaxId_Postures()
    imgdata = base64.b64decode(base64_message)
    filename = '../yoga_pose_detection_webapp/static/Photos/'+userid+"/"+str(id)+".jpg"  # I assume you have a way of picking unique filenames
    with open(filename, 'wb') as f:
        f.write(imgdata)
    return str(id)+".jpg"

def login(userid="NA", pass1="NA"):
    val = []
    conn = connect()
    cursor = conn.cursor()
    try:
        # Call the stored procedure directly
        cursor.callproc('userlogin', [userid, pass1])

        # Fetch all data returned by the stored procedure
        val = cursor.fetchall()
        print("Fetched:", val)

        conn.commit()
    except Exception as e:
        print("Error while executing stored procedure:", e)
    finally:
        cursor.close()
        conn.close()

    return val
def getUserDetails(userid="NA") : 
    val='NA'
    conn = connect()    
    cursor = conn.cursor()
    try:
        query = "SELECT * FROM userdetails WHERE userid = %s"  # Adjust table and column names as needed
        cursor.execute(query, (userid,))

        val = cursor.fetchall()  # Fetch all matching records
        print("Fetched Data:", val)

    except mysql.connector.Error as err:
        print("Error:", err)

    finally:
        cursor.close()
        conn.close() 
    return val 

def convertToBase64(message='NA') :
    message_bytes = message.encode('ascii')
    base64_bytes = base64.b64encode(message_bytes)
    base64_message = base64_bytes.decode('ascii')
    print(base64_message)
    return base64_message

def convertFromBase64(base64_message='NA') :
    base64_bytes = base64_message.encode('ascii')
    message_bytes = base64.b64decode(base64_bytes)
    message = message_bytes.decode('ascii')
    print(message)
    return message

def insertUser(userid, password, username, address, mobile, email, gender, dob, state, city, profession):
    """
    Inserts a new user using the MySQL stored procedure 'insertUser'.
    Updated parameter list as per the Django registration form.
    """
    conn = connect()
    cursor = conn.cursor()
    try:
        # Call your stored procedure with updated parameter order
        args = [userid, password, username, address, mobile, email, gender, dob, state, city, profession]
        cursor.callproc('insertUser', args)

        conn.commit()
        print(" User inserted successfully via stored procedure")

    except Exception as e:
        print(" Error inserting user:", e)
        raise e

    finally:
        cursor.close()
        conn.close()

def updatePass(userid='NA',pass1='NA') : 
    val='NA'
    conn = connect()    
    cursor = conn.cursor()
    args = [userid,pass1]
    args1=cursor.callproc('updatePass', args)
    #print("Return value:", args1)
    #for result in cursor.stored_results():
       # val=result.fetchall()
        #print(result.fetchall())
    conn.commit()
    conn.close()
def news_exists(
    symbol,
    url
):

    con = None
    cursor = None

    try:

        con = connect()

        if con is None:
            return False

        cursor = con.cursor(
            dictionary=True
        )

        query = """
            SELECT id
            FROM financial_news
            WHERE symbol = %s
            AND url = %s
            LIMIT 1
        """

        cursor.execute(
            query,
            (
                symbol,
                url
            )
        )

        result = cursor.fetchone()

        return result is not None

    except mycon.Error as e:

        print(
            "News exists error:",
            e
        )

        return False

    finally:

        if cursor is not None:
            cursor.close()

        if con is not None:
            con.close()


# =========================================================
# INSERT NEWS
# =========================================================

def insert_news(
    symbol,
    title,
    description,
    url,
    source,
    published_at,
    sentiment,
    sentiment_score
):

    con = None
    cursor = None

    try:

        con = connect()

        if con is None:
            return False

        cursor = con.cursor()

        query = """
            INSERT INTO financial_news
            (
                symbol,
                title,
                description,
                url,
                source,
                published_at,
                sentiment,
                sentiment_score
            )

            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s
            )
        """

        cursor.execute(
            query,
            (
                symbol,
                title,
                description,
                url,
                source,
                published_at,
                sentiment,
                sentiment_score
            )
        )

        con.commit()

        return True

    except mycon.IntegrityError:

        # Article already exists
        if con is not None:
            con.rollback()

        return False

    except mycon.Error as e:

        print(
            "Insert news error:",
            e
        )
        try:
            if cursor is not None:
                cursor.close()

            if con is not None:
                con.close()
        except Exception as e:
            print("err")
         

        return False

    finally:

        if cursor is not None:
            cursor.close()

        if con is not None:
            con.close()


# =========================================================
# GET NEWS FROM LAST N DAYS
# =========================================================

def get_news(
    symbol,
    days=8
):

    con = None
    cursor = None

    try:

        con = connect()

        if con is None:
            return []

        cursor = con.cursor(
            mycon.cursors.DictCursor
        )

        query = """
            SELECT
                id,
                symbol,
                title,
                description,
                url,
                source,
                published_at,
                sentiment,
                sentiment_score
            FROM financial_news
            WHERE symbol = %s
            AND published_at >=
                DATE_SUB(
                    NOW(),
                    INTERVAL %s DAY
                )
            ORDER BY
                published_at DESC
        """

        cursor.execute(
            query,
            (
                symbol,
                days
            )
        )

        return cursor.fetchall()

    except mycon.Error as e:

        print(
            "Get news error:",
            e
        )

        return []

    finally:
        try:
            if cursor is not None:
                cursor.close()

            if con is not None:
                con.close()
        except Exception as e:
            print("err")


def get_holding_by_id(holding_id, userid):

    con = mycon.connect()
    cursor = None

    if con is None:
        return None

    try:

        cursor = con.cursor()

        query = """
            SELECT
                id,
                userid,
                company,
                symbol,
                quantity,
                purchase_price,
                purchase_date
            FROM user_holdings
            WHERE id = %s
            AND userid = %s
        """

        cursor.execute(
            query,
            (holding_id, userid)
        )

        row = cursor.fetchone()

        return row

    except mycon.Error as e:

        print("Error getting holding:", e)

        return None

    finally:

        if cursor is not None:
            cursor.close()

        if con is not None:
            con.close()


# ---------------------------------------------------------
# Delete Holding
# ---------------------------------------------------------
def delete_holding(holding_id, userid):

    con = connect()
    cursor = None

    if con is None:
        return False

    try:

        cursor = con.cursor()

        query = """
            DELETE FROM user_holdings
            WHERE id = %s
            AND userid = %s
        """

        cursor.execute(
            query,
            (holding_id, userid)
        )

        con.commit()

        if cursor.rowcount > 0:
            return True

        return False

    except mycon.Error as e:

        print("Error deleting holding:", e)

        return False

    finally:

        if cursor is not None:
            cursor.close()

        if con is not None:
            con.close()


# ---------------------------------------------------------
# Check Whether User Owns Stock
# ---------------------------------------------------------
def get_user_holding1(userid, symbol):

    con = mycon.connect()
    cursor = None

    if con is None:
        return None

    try:

        cursor = con.cursor()

        query = """
            SELECT
                id,
                userid,
                company,
                symbol,
                quantity,
                purchase_price,
                purchase_date
            FROM user_holdings
            WHERE userid = %s
            AND symbol = %s
            LIMIT 1
        """

        cursor.execute(
            query,
            (userid, symbol)
        )

        row = cursor.fetchone()

        return row

    except mycon.Error as e:

        print("Error checking holding:", e)

        return None

    finally:

        if cursor is not None:
            cursor.close()

        if con is not None:
            con.close()


# ---------------------------------------------------------
# Get Average Purchase Price
# ---------------------------------------------------------
def get_average_purchase_price(userid, symbol):

    con = mycon.connect()
    cursor = None

    if con is None:
        return 0

    try:

        cursor = con.cursor()

        query = """
            SELECT
                SUM(quantity * purchase_price)
                / NULLIF(SUM(quantity), 0)
            FROM user_holdings
            WHERE userid = %s
            AND symbol = %s
        """

        cursor.execute(
            query,
            (userid, symbol)
        )

        row = cursor.fetchone()

        if row and row[0] is not None:
            return float(row[0])

        return 0

    except mycon.Error as e:

        print(
            "Error getting average purchase price:",
            e
        )

        return 0

    finally:

        if cursor is not None:
            cursor.close()

        if con is not None:
            con.close()
def get_holding_summary(userid, symbol):
    con = None
    cursor = None

    try:
        con = connect()

        if con is None:
            return {
                "quantity": 0,
                "average_purchase_price": 0,
                "total_investment": 0
            }

        cursor = con.cursor()

        query = """
            SELECT
                quantity,
                purchase_price
            FROM user_holdings
            WHERE userid = %s
              AND symbol = %s
        """

        cursor.execute(query, (userid, symbol))

        rows = cursor.fetchall()

        if not rows:
            return {
                "quantity": 0,
                "average_purchase_price": 0,
                "total_investment": 0
            }

        total_quantity = 0
        total_investment = 0

        for row in rows:

            quantity = float(row[0] or 0)
            purchase_price = float(row[1] or 0)

            total_quantity += quantity

            total_investment += (
                quantity * purchase_price
            )

        if total_quantity > 0:

            average_purchase_price = (
                total_investment /
                total_quantity
            )

        else:

            average_purchase_price = 0

        return {
            "quantity": total_quantity,
            "average_purchase_price": average_purchase_price,
            "total_investment": total_investment
        }

    except Exception as e:

        print("Holding Summary Error:", e)

        return {
            "quantity": 0,
            "average_purchase_price": 0,
            "total_investment": 0
        }

    finally:

        if cursor is not None:
            cursor.close()

        if con is not None:
            con.close()