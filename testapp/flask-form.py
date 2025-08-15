#!/bin/python3

import base64
from flask import Flask, render_template, redirect, request, url_for,flash,g,session
import requests
import json
from re import match,MULTILINE,IGNORECASE,DOTALL
from datetime import datetime, date, timedelta, timezone
from flask_wtf import FlaskForm
from wtforms import SelectField
from math import ceil
import pytz
from flask_sqlalchemy import SQLAlchemy
# from flask_login import LoginManager
from waitress import serve
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from os import getenv, environ
from dotenv import load_dotenv


load_dotenv()
logger = logging.getLogger('waitress')
logger.setLevel(logging.INFO)
app = Flask(__name__)
app.secret_key = getenv('SECRET_KEY')
app.permanent_session_lifetime = timedelta(days=90)
app.config['SQLALCHEMY_DATABASE_URI']= 'sqlite:///users.sqlite3'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

#############################
### DATE AND TIME SORTING ###
#############################

class dbalerts(db.Model):
    _id = db.Column("id",db.Integer,primary_key=True)
    name = db.Column(db.String(30))
    username = db.Column(db.String(30))
    alerttype = db.Column(db.String(30))
    message = db.Column(db.String(200))
    acknowledged = db.Column(db.Boolean, default=False)
    def __init__(self, name,username,alerttype,message,acknowledged):
        self.name = name
        self.username = username
        self.alerttype = alerttype
        self.message = message
        self.acknowledged = acknowledged

def add_alert(**kwargs):
    with app.app_context():
        y=''
        for i, x in enumerate(kwargs['message']):
            if i == 0:
                y = x
            else:
                y =  f'{y}<br>{x}'
        y= y.strip()
        print(y)
        alerts = dbalerts(kwargs['name'],kwargs['username'],kwargs['alerttype'],y,False) 
        db.session.add(alerts)
        db.session.commit()


def to_UTC_DST(native_dt):
    tz = pytz.timezone('US/Pacific')
    utc_dt = tz.localize(native_dt, is_dst=None).astimezone(pytz.utc)
    return utc_dt



#################
### VARIABLES ###
#################

global dailyTimes
global dailyDiffID
global allGood
global fmt
completeMsg = []
dailyDiffID=[]
dailyTimes=[]
t = 0
i = 0
allGood = 0
dailyDiffTime = 0
dailyDiffID = ''
startWorkTime = ''
endWorkTime = ''
orgName = ''
fmt = '%Y-%m-%dT%H:%M:%SZ'




####################
### API URL INFO ###
####################

company = getenv('COMPANY_SHORT')
publickey= getenv('PUBLICKEY')
privatekey= getenv('PRIVATEKEY')
cwUrl = "https://na.myconnectwise.net/v4_6_release/apis/3.0/"
clientId = getenv('CLIENTID')
cwToken = base64.b64encode("{}+{}:{}".format(company, publickey, privatekey).encode('utf-8'))
cwHeaders = {"Authorization": "Basic {}".format(str(cwToken,'utf-8')), 'clientId': clientId, "Content-Type": "application/json"}



##########################
### USER ID Assignment ###
##########################


def getMembers():
    class user:
        def __init__(self,userName,userIdent,userID,diffType):   
            self.userName = userName
            self.userIdent = userIdent
            self.userId = userID
            self.diffType = diffType
	
    global options
    options = []
    memberUrlList = requests.get("https://na.myconnectwise.net/v4_6_release/apis/3.0/system/info/members?conditions=inactiveFlag=false and licenseClass='F' and id>160 and id not in (196,199,215,194,191,179)",headers=cwHeaders)
    
    userUrlList = json.loads(memberUrlList.text)
    for item in userUrlList:
        exec(f'global {item["firstName"]}; {item["firstName"]} = user("{item["fullName"]}","{item["identifier"]}","{item["id"]}","Diff")' )
        exec(f'global options; options += ["{item["firstName"]}"]')
    print(options)
    global newOptions
    newOptions = [('None','')]
    for item in options:
        newOptions += [(item,item)]
getMembers()


#####################
### MATH FUNCTION ###
#####################

def mathup(i):
    i = (i *10) / 10
    t = i % 1 
    if t  > .50 and t <= .75:
        return (i - (i % 1) + .75)
    elif t > .75:
        return ceil(i - (i % 1) + 1)
    elif t == 0: 
        return i
    else:
        return i - (i % 1) + .5
    
##################################
### JSON DATA FOR TICkET ENTRY ###
##################################

def data(**kwargs):
    # data(dailyDiffID='',user='',userIdent='',userName='',startWorkTime='',endWorkTime='',dailyDiffTime='')
    # isDst
    newStartTime = datetime.strptime(kwargs['startWorkTime'], '%Y-%m-%dT%H:%M:%SZ')
    newStopTime = datetime.strptime(kwargs['endWorkTime'], '%Y-%m-%dT%H:%M:%SZ')
    newStart = to_UTC_DST(newStartTime)
    newStop = to_UTC_DST(newStopTime)
    # if is_dst(newStartTime,timezone="US/Pacific"):
    #     newStart = newStartTime + timedelta(hours = 7)
    #     newStop = newStopTime+ timedelta(hours = 7)
    # else:    
    #     newStart = newStartTime + timedelta(hours = 8)
    #     newStop = newStopTime+ timedelta(hours = 8) 
    # # print(newStart)
    # print(newStop)
    

    if kwargs['diffType'] == "Diff":
        diffType = "Daily Differential"
    elif kwargs['diffType'] == "Disp":
        diffType = "Daily Dispatch"
    # print (diffType)
    load_dotenv()
    dataBody = {
    "company": {
        "id": int(getenv('COMPANYID')),
        "identifier": getenv('COMPANY'),
        "name": getenv('COMPANY_CUSTOMER'),
        "_info": {
            "company_href": "https://api-na.myconnectwise.net/v4_6_release/apis/3.0/company/companies/19299",
            "mobileGuid": getenv('MOBILEGUID')
        }
    },
    "chargeToId": kwargs['dailyDiffID'],
    "chargeToType": "ServiceTicket",
    "member": {
        "id": kwargs['userId'],
        "identifier": kwargs['userIdent'],
        "name": kwargs['userName']
    },
    "locationId": 11,
    "businessUnitId": 1,
    "workType": {
    "id": 37,
    "name": "Lost / Wasted"
    },
    "agreement": {
        "id": 5,
        "name": "Internal Agreement",
        "type": "Managed Services - Legacy",
        "_info": {
        "agreement_href": "https://api-na.myconnectwise.net/v4_6_release/apis/3.0/finance/agreements/5",
        "typeId": "30"
        }
    },
    "timeStart": newStart.strftime(fmt),
    "timeEnd": newStop.strftime(fmt),
    "hoursDeduct": kwargs['dailyDiffTime'] + 1, #offset for lunch hour
    "actualHours": 7 - kwargs['dailyDiffTime'] , #offset for lunch hour (-1)
    "billableOption": "DoNotBill",
    "notes": "Daily Entry",
    "addToDetailDescriptionFlag": False,
    "addToInternalAnalysisFlag": False,
    "addToResolutionFlag": False,
    "emailResourceFlag": False,
    "emailContactFlag": False,
    "emailCcFlag": False,
    "hoursBilled": mathup(kwargs['dailyDiffTime'] +1), #offset for lunch hour
    "invoiceHours": mathup(kwargs['dailyDiffTime'] +1 ), #offset for lunch hour
    "enteredBy": kwargs['userIdent'],
    "dateEntered": newStop.strftime(fmt),
    "status": "Open",
    "ticket": {
        "id": kwargs['dailyDiffID'],
        "summary": diffType
    }
    }
    return dataBody


################################
### API GET DD TICKET NUMBER ###
################################

def get_cw_dailyDiff(day,username,**kwargs):
    # print(startDate)
    newStartTime = day
    
    newStopTime = day + timedelta(hours=23,minutes=59)
    
    filterdateStart = newStartTime.strftime(fmt)
    filterdateEnd = newStopTime.strftime(fmt)

    # print(filterdateStart,filterdateEnd)
    try:
        # d = requests.get(cwUrl + 'service/tickets?conditions=summary="Daily Differential" and dateEntered > %s and dateEntered < %s' %(filterdateStart,filterdateEnd), headers=cwHeaders)
        d = requests.get(cwUrl + 'service/tickets?conditions=summary contains "Daily" and dateEntered > [%s] and dateEntered < [%s]' %(filterdateStart,filterdateEnd), headers=cwHeaders)
        # request has been made
        # print(d.text)
        # print(d.text)
        # d.raise_for_status()
        if d.status_code != 200:
            #flashmsg = [d.text]
            flashmsg = [newStartTime]
            if 'autosubmit' in kwargs:
                add_alert(name=username,username=eval(username).userName,alerttype='alert-danger',message=flashmsg)
            else:
                flash(flashmsg,"alert-danger")
            return 69
        # d.raise_for_status()
    except:
        raise
    return d.json()




###############################
### MAIN API REST EXECUTION ###
###############################
  
def get_cw_timeEntries(username,day,**kwargs):
    userId = eval(username).userId
    fmt = '[%Y-%m-%dT%H:%M:%SZ]'
    # print("DAY TIME: %s" %day)
    filterdateStart = day
    filterdateEnd = day + timedelta(hours=23,minutes = 59)
    # newStartTime = datetime.strptime(day, '%Y-%m-%d %H:%M:%S')
    # newStopTime = datetime.strptime(day, '%Y-%m-%d %H:%M:%S')
    # filterdateStart = day + timedelta(hours = 8)
    # filterdateEnd = day+ timedelta(hours = 8)
    filterdateStart = to_UTC_DST(filterdateStart)
    filterdateEnd = to_UTC_DST(filterdateEnd)
    filterdateStart = filterdateStart.strftime(fmt)
    filterdateEnd = filterdateEnd.strftime(fmt)
    # print(filterdateStart,filterdateEnd)

    # day = today - timedelta(days = today.weekday() +1)
    # filterdateStart = '[{}T00:00:00Z]'.format(day)
    # filterdateEnd = '[{}T23:59:59Z]'.format(day)

    # print(filterdateStart)
    betweenTimeStart = ' and timeStart > %s' %(filterdateStart)
    betweenTimeEnd = ' and timeStart < %s' %(filterdateEnd)
    try:
        #r = requests.get(cwUrl + "time/entries?conditions=member/id="+ userId + " and timestart>"+ datestart +" and timestart<" + dateend + extra, headers=cwHeaders)
        r = requests.get(cwUrl + "time/entries?conditions=member/id="+ str(userId) + betweenTimeStart + betweenTimeEnd, headers=cwHeaders)
        # request has been made
        #print(r.text)
        # print(r.status_code)
        apierror = "Incorrect public/private key"
        if r.status_code != 200:
            if apierror in r.text:
                flashmsg = ['Incorrect public/private key for Connectwise.']
            else:
                flashmsg = [r.text]
            if 'autosubmit' in kwargs:
                add_alert(name=username,username=eval(username).userName,alerttype='alert-danger',message=flashmsg)
            else:
                flash(flashmsg,"alert-danger")
            return 69
        
        # r.raise_for_status()
    except:
        # print(r.text)
        raise
    return r.json()


def date_range(start,stop,username,diffType,**kwargs):
    userId = eval(username).userId
    global allGood
    # print(start,stop)
    start = datetime.strptime('{}'.format(start), '%Y-%m-%d')
    stop = datetime.strptime('{}'.format(stop), '%Y-%m-%d')
    # print(start,stop)
    if start > stop:
        flashMsg = ["Start date can't be past end date."]
        flash(flashMsg,"alert-danger")
        allGood += 1
        return 1
    else:
        global foundDaily
        global activeDay # If you want to use this outside of functions
        global timeEntries
        global dailyDiff
        global startWorkTime
        global endWorkTime
        global day
        global dailyDiffID
        global dailyDispID
        global dailyTimes
        foundDaily = 0
        activeDay = []
        dailyDiffID = []
        dailyDispID =[]
        dailyTimes = []
        dates = []
        diff = (stop-start).days
        foundMsg = ["Daily Diff Entry found. Skipping the following:"]
        sendMsgDiff = []
        sendMsgDiffList = ''
        sendMsgDisp = []
        sendMsgDispList =''
        
        for i in range(diff+1):
            t = 0
            day = start + timedelta(days=i)
            dates.append(day)
            # with open('DailyDiffTicket.json', 'w') as file:
            #     json.dump(get_cw_timeEntries(userId,day), file, indent=2)
            if day.weekday() < 5:
                timeEntries = get_cw_timeEntries(username,day,**kwargs)
                if timeEntries == 69:
                    return 69
                for x in timeEntries:
                    x = str(x)
                    checkDiffEntry = match(r".*'id': \d{5}, ('summary': 'Daily Differential'),.*",x,MULTILINE)
                    checkDispatchEntry = match(r".*'id': \d{5}, ('summary': 'Daily Dispatch'),.*",x,MULTILINE)
                    # print(x)
                    if checkDiffEntry:
                        sendMsgDiff.append(day)
                        sendMsgDiffList = sendMsgDiff
                        # sendMsgDiffList = '\n'.join([u for u in sendMsgDiff])
                        # print("DAILY DIFF/DISPATCH FOUND AT: %s"% day)
                        foundDaily = 1
                    if checkDispatchEntry:
                        sendMsgDisp.append(day)
                        sendMsgDispList = sendMsgDisp
                        # sendMsgDispList = '\n'.join([u for u in sendMsgDisp])
                        # print ("DISPATCH FOUND: %s"%checkDispatchEntry.group(1))
                        foundDaily = 1
                    if foundDaily == 1:
                        break
                    #print(r1.group(1))
                    ticketHours = match(r".*\'actualHours\'\: (\d+.\d+).*",x,MULTILINE)
                    if ticketHours:
                        t = t + float(ticketHours.group(1))
                    #print(ticketHours.group(1))
                dailyDiff = get_cw_dailyDiff(day,username,**kwargs)
                if foundDaily == 0:
                    for z in dailyDiff:
                        z = str(z)
                        # print(z)
                        ticketID = match(r".*: (\d{5}), 'summary': 'Daily Differential'.*",z, MULTILINE)
                        dispatchID = match(r".*: (\d{5}), 'summary': 'Daily Dispatch'.*",z, MULTILINE)
                        # orgID = match(r'.*\'id\': (\d{5}).*',z,MULTILINE)
                        # print(ticketID)
                        # print(ticketID.group(1))
                        if ticketID:
                            dailyDiffID.append(ticketID.group(1))
                            # print(dailyDiffID)
                        if dispatchID:
                            dailyDispID.append(dispatchID.group(1))
                else:
                    pass
            if foundDaily == 0 and day.weekday() < 5:
                # print(day,day.date())
                activeDay.append(day.date())
                dailyTimes.append(t)
            else:
                foundDaily = 0
                continue
            # print(dailyTimes)
        if dates:
            # print(dates)
            # print(dailyDiffID)
            # print(dailyDispID)
            # print(dailyTimes)

                # messagebox.showinfo("Info","%s%s"% (foundMsg,sendMsgDispList))
                # textbx2.config(text = "%s %s" % (foundMsg,sendMsgList))
                # textbx2.grid(row=4,column=0)
            # msgBox.configure(state=NORMAL)
            # print(activeDay)
            if activeDay:
                # print(activeDay)
                info= 'Attempting to create time entry for the following:\n'
                # msgBox.insert("end","Attempting to create time entry for the following:\n")
                infoList =[info]
                # print(f'Activeday= {activeDay}')
                for t,tmpday in enumerate(activeDay):
                    # print (tmpday)
                    tmpday = tmpday.strftime('%a %d %b %Y')
                    if diffType == "Diff":
                        # print(f'tmpday= {tmpday}')
                        # print(f'(dailyDiffID= {dailyDiffID[t]}')
                        # print(f'dailyTimes= {dailyTimes[t]}')
                        infoList.append('%s | Daily Diff Ticket# %s | Total ticket time: %s'%(tmpday,dailyDiffID[t],round(dailyTimes[t],2)))
                        # info = "%s%s\nDaily Diff Ticket# %s\nTotal time entry: %s\n"%(info,tmpday,dailyDiffID[t],round(dailyTimes[t],2))  
                        # msgBox.insert("end", "%s | Daily Diff Ticket# %s | Total time entry: %s\n"%(tmpday,dailyDiffID[t],round(dailyTimes[t],2)))
                    elif diffType == "Disp":
                        infoList.append('%s | Daily Dispatch Ticket# %s | Total ticket time: %s'%(tmpday,dailyDiffID[t],round(dailyTimes[t],2)))
                        # info = "%s%s | Daily Dispatch Ticket# %s | Total time entry: %s\n"%(info,tmpday,dailyDiffID[t],round(dailyTimes[t],2))  
                        # msgBox.insert("end", "%s | Daily Dispatch Ticket# %s | Total time entry: %s\n"%(tmpday,dailyDispID[t],round(dailyTimes[t],2)))
                # infoList = [info]
                if 'autosubmit' in kwargs:
                    add_alert(name=username,username=eval(username).userName,alerttype='alert-primary',message=infoList)
                else:
                    flash(infoList,"alert-primary")
                # print(dates) # Print it, or even make it global to access it outside this
            if not sendMsgDiffList== '':
                warnDiff = foundMsg
                for x in sendMsgDiffList:
                    y = x.strftime('%a %d %b %Y')
                    warnDiff.append(y)
                if 'autosubmit' in kwargs:
                    add_alert(name=username,username=eval(username).userName,alerttype='alert-warning',message=warnDiff)
                else:
                    flash(warnDiff,"alert-warning")
                # messagebox.showinfo("Info","%s%s"% (foundMsg,sendMsgDiffList))
            if not sendMsgDispList == '':
                #warnDisp = []
                warnDisp = foundMsg
                
                for x in sendMsgDispList:
                    y = x.strftime('%a %d %b %Y')
                    warnDisp.append(y)
                # sendMsgDispList = sendMsgDispList.strftime('%a %d %b %Y')
                # success= ['%s%s'%(foundMsg,sendMsgDispList)]
                if 'autosubmit' in kwargs:
                    add_alert(name=username,username=eval(username).userName,alerttype='alert-warning',message=warnDisp)
                else:
                    flash(warnDisp,"alert-warning")
        else:
            wrnList = ['Make sure the end date is later than start date.\nProcess canceled.\n']
            if 'autosubmit' in kwargs:
                add_alert(name=username,username=eval(username).userName,alerttype='alert-danger',message=wrnList)
            else:
                flash(wrnList,"alert-danger")
            # print('Make sure the end date is later than start date')
        return 1
    # print("Final Post",startWorkTime)
    #POST DATA POINTS TO CW AND CREATE TIME ENTRY
    # cw_post_DailyDiffTime(dailyDiffID,dailyDiffTime)

####################################
### Create Daily Diff Time Entry ###
####################################

def cw_post_DailyDiffTime(**kwargs):
    global completeMsg
    # filterdateStart = '[{}T00:00:00Z]'.format(day)
    # filterdateEnd = '[{}T23:59:59Z]'.format(day)
    # print(filterdateStart,filterdateEnd)
    global allGood
    try:
        # print(data(dailyDiffID=kwargs['dailyDiffID'],user=kwargs['user'],userIdent=kwargs['userIdent'],userName=kwargs['userName'],startWorkTime=kwargs['startWorkTime'],endWorkTime=kwargs['endWorkTime'],dailyDiffTime=kwargs['dailyDiffTime']))
        userData = data(dailyDiffID=kwargs['dailyDiffID'],userId=kwargs['userId'],userIdent=kwargs['userIdent'],userName=kwargs['userName'],startWorkTime=kwargs['startWorkTime'],endWorkTime=kwargs['endWorkTime'],dailyDiffTime=kwargs['dailyDiffTime'],diffType=kwargs['diffType'] )
        strjsondata = json.dumps(userData, ensure_ascii=False)
        # print(strjsondata)
        d = requests.post(cwUrl + 'time/entries', data=strjsondata ,headers=cwHeaders)
        # print(d.text)
        msgTxt = d.text
        msgPattern = r'.*"message":\s*\"(Please[\w,\. ]*)\"\,.*'
        msgRe = match(msgPattern,msgTxt,flags=MULTILINE|IGNORECASE|DOTALL)
        # print(msgTxt)
        # print(msgRe)
        if msgRe:
            msgReflash = ["Entry for date %s had an error for ticket #%s :\n%s"%(kwargs['dayCheck'],kwargs['dailyDiffID'],msgRe.group(1))]
            if 'autosubmit' in kwargs:
                add_alert(name=kwargs['name'],username=kwargs['userName'],alerttype='alert-danger',message=msgReflash)
            else:
                flash(msgReflash,"alert-danger")
            allGood += 1
        # d.raise_for_status()
        # print(d.status_code)
        if d.status_code != 201:
            statusFlash = ["%s"%(d.text)]
            if 'autosubmit' in kwargs:
                add_alert(name=kwargs['name'],username=kwargs['userName'],alerttype='alert-danger',message=statusFlash)
            else:
                flash(statusFlash,"alert-danger")
        # d.raise_for_status()
        times = round (8 - float(kwargs['dailyDiffTime']),2)
        completeMsg.append("%s - Successfully added: %s hours to ticket #%s. "%(kwargs['dayCheck'],times,kwargs['dailyDiffID']))
    except:
        raise
    # return d.json()
    #json.dumps(data) #d.json()

def cw_get_put_Entries(ticketID,memberID,username,**kwargs):
    global completeMsg
    try:
        #r = requests.get(cwUrl + "time/entries?conditions=member/id="+ user + " and timestart>"+ datestart +" and timestart<" + dateend + extra, headers=cwHeaders)
        # r = requests.get(cwUrl + "time/sheets?conditions=member/id="+ user + " and datestart>" + datestart, headers=cwHeaders)
        # strjsondata = json.dumps(entry, ensure_ascii=False)
        r = requests.get(cwUrl + "/schedule/entries?conditions=type/id=4 AND objectid=%s AND member/id=%s"%(ticketID,memberID), headers=cwHeaders)
        txt = r.text
        # print(txt)
        entryPattern = r'.*{"id":(\d{5,}).*'
        entryID = match(entryPattern,txt,IGNORECASE)
        # if entryID:
        #     print('pattern')
        #     print(entryID.group(1))
        if txt.find('"doneFlag":true')  > 1 :
            completeMsg.append("Note: Resource entry already closed out.")
            # flash(resourceFlash,"alert-success")
            pass
        elif txt.find('"doneFlag":false') > 1:
            # print(txt)
            jsonTxt = txt.replace('"doneFlag":false,','"doneFlag":true,')
            jsonTxt = jsonTxt.replace('[','')
            jsonTxt = jsonTxt.replace(']','')
            print(jsonTxt)
            json_object = json.loads(jsonTxt)
            strjsondata = json.dumps(json_object,ensure_ascii=False)
            if entryID:
                d = requests.put(cwUrl + "/schedule/entries/%s"%entryID.group(1),data=strjsondata, headers=cwHeaders)
                completeMsg.append("Note: Resource entry marked as done.")
                # flash(resourceFlash,"alert-success")
            else:
                completeMsg.append("Note: No resource entries found.")
                # flash(resourceFlash,"alert-primary")
            # request has been made
            # print(d.status_code)
            if d.status_code != 200:
                resourceFlash = ["%s"%(d.text)]
                if 'autosubmit' in kwargs:
                    add_alert(name=username,username=eval(username).userName,alerttype='alert-danger',message=resourceFlash)
                else:
                    flash(resourceFlash,"alert-danger")
            # d.raise_for_status()
        else:
            resourceFlash = ["No scheduled entries found."]
            if 'autosubmit' in kwargs:
                add_alert(name=username,username=eval(username).userName,alerttype='alert-primary',message=resourceFlash)
            else:
                flash(resourceFlash,"alert-primary")
            # msgBox.configure(state=NORMAL)
            # msgBox.insert("end", "No scheduled entries found.\n")
            # msgBox.configure(state=DISABLED)
    except:
        # print(r.text)
        raise
    # return r.json()

def main(username,startDate,endDate,start,stop,diffCheck,**kwargs):
    global allGood
    global completeMsg
    dateStartCheck = datetime.strptime(startDate,'%Y-%m-%d')
    dateEndCheck = datetime.strptime(endDate,'%Y-%m-%d')
    if diffCheck == 'on':
        diffType = 'Disp'
    elif diffCheck == 'off':
        diffType = 'Diff'
    if username == "None":
        flashMsg = ["Please select a name from the list."]
        flash(flashMsg,"alert-danger")
    elif dateStartCheck.weekday() >= 5 and dateEndCheck.weekday() >= 5:
        flashMsg = ["Both Start and End Dates can't be on a weekend."]
        flash(flashMsg,"alert-danger")
    else:
        test = date_range(startDate,endDate,username,diffType=diffType,**kwargs)
        if test == 69:
            return 69
        # print(get_cw_dailyDiff(startDate,endDate))
        if diffType == "Diff":
            typeID = dailyDiffID
        elif diffType == "Disp":
            typeID = dailyDispID
        for y, x in enumerate(typeID):
            # print(y,x)
            cw_post_DailyDiffTime(dailyDiffID=x,name=username,userId=eval(username).userId,userIdent=eval(username).userIdent,userName=eval(username).userName,startWorkTime="%sT%s:00Z"%(activeDay[y],start),endWorkTime="%sT%s:00Z"%(activeDay[y],stop),dailyDiffTime=dailyTimes[y],diffType=diffType,dayCheck=activeDay[y].strftime('%a %d %b %Y'),**kwargs)
        if allGood == 0:
            for y, x in enumerate(typeID):
                # print(y,x)
                cw_get_put_Entries(x,eval(username).userId,username,**kwargs)
            cmplt = ["Complete."]
            cmplt.extend(completeMsg)
            if 'autosubmit' in kwargs:
                add_alert(name=username,username=eval(username).userName,alerttype='alert-success',message=cmplt)
            else:
                flash(cmplt,"alert-success")
        allGood = 0
        cmplt = []
        completeMsg = []
            # print(data(dailyDiffID=x,user=user,userIdent=userIdent,userName=userName,startWorkTime="%s%s"%(dates[y],startWorkTime),endWorkTime="%s%s"%(dates[y],endWorkTime),dailyDiffTime=dailyTimes[y]))


###################################################################################################
#################################                                 #################################
#################################          WEB/FORM CODE          #################################
#################################                                 #################################
###################################################################################################


class users(db.Model):
    _id = db.Column("id",db.Integer,primary_key=True)
    name = db.Column(db.String(50))
    username = db.Column(db.String(50))
    start = db.Column(db.String(10))
    stop = db.Column(db.String(10))
    diffCheck = db.Column(db.String(10))
    autosubmit = db.Column(db.String(5), default= 'no')
    def __init__(self, name,username,start,stop,diffCheck,autosubmit):
        self.name = name
        self.username = username
        self.start = start
        self.stop = stop
        self.diffCheck = diffCheck
        self.autosubmit = autosubmit


@app.after_request
def after_request(response):
    customHeader = request.headers.get('X-Authentik-Name')
    ipheader = request.headers.get('Cf-Connecting-Ip')
    timestamp = datetime.now(tz=pytz.timezone("America/Los_Angeles")).strftime('[%Y-%b-%d %H:%M:%S]')

    #  logger.error('%s %s %s %s %s %s', timestamp, request.remote_addr, request.method, request.scheme, request.full_path, response.status)
    logger.info('%s %s %s %s %s %s %s', timestamp, ipheader,customHeader, request.method, request.scheme, request.full_path, response.status)
    return response

class CustomForm(FlaskForm):
    username = SelectField(u'User', choices=newOptions, default=None)

def checkMatch(**kwargs):
    # print(kwargs["check"])
    # print(kwargs["formType"])
    # print(kwargs)
    if kwargs['authentikName'] != '':
        userForm = kwargs["formType"]
        userForm.username.default = kwargs['authentikName']
        userForm.process()
    if kwargs["check"] in kwargs:
        userForm = kwargs["formType"]
        userForm.username.default = kwargs[kwargs["check"]]
        # print(kwargs[kwargs["check"]])
        userForm.process()
        # print('not empty')

def defaultDateTime(**kwargs):
    yesterday = date.today() - timedelta(days = 1)
    if yesterday.weekday() >= 5:
        days = yesterday.weekday() - 4
        lastWeekday = yesterday - timedelta(days=days)
        yesterday = lastWeekday
    defaults = {'start':'07:00','stop':'16:00','endDate':yesterday,'startDate':yesterday,'diffCheck':'off'}
    for x in kwargs:
        defaults[x]=(kwargs[x])
    return defaults


@app.route("/",methods = ["POST","GET"])
def index():
    session.permanent = True
    # print(f'Args: {args}')
    session['authentikName'] = authentikName = request.headers.get('X-Authentik-Name')
    session['authentikUserName'] = authentikUserName = request.headers.get('X-Authentik-Username')
    found_user = users.query.filter_by(username=session['authentikUserName']).first()
    if found_user:
        session['name'] = found_user.name
        session['startTime'] = found_user.start
        session['stopTime'] = found_user.stop
        session['autosubmit']= found_user.autosubmit
        session['diffCheck'] = found_user.diffCheck
    else:
        usr = users(session['authentikName'],session['authentikUserName'], '','','','off')
        db.session.add(usr)
        # alerts = alerts(session['authentikName'],session['authentikUserName'],'','','',) 
        # db.session.add(alerts)
        db.session.commit()

    userForm = CustomForm()
    args = request.args
    today = date.today()
    if request.method == "POST":
        # username = request.form["username"]
        startDate = request.form["startDateForm"]
        endDate = request.form["endDateForm"]
        # start = request.form["startTimeForm"]
        # stop = request.form["endTimeForm"]
        session['username'] = request.form["username"]
        session['startTime'] = request.form["startTimeForm"]
        session['stopTime'] = request.form["endTimeForm"]
        try:
            # diffCheck = request.form["diffCheck"]
            session['diffCheck'] = request.form["diffCheck"]
        except:
            # diffCheck = 'off'
            session['diffCheck'] = 'off'
        try:
            # autosubmitCheck = request.form["autosubmitCheck"]
            session['autosubmitCheck'] = request.form["autosubmitCheck"]
        except:
            # autosubmitCheck = 'off'
            session['autosubmitCheck'] = 'off'
        # print(diffCheck)
        return  redirect(url_for("user",username=session['username'],startDate=startDate,endDate=endDate,start=session['startTime'],stop=session['stopTime'],diffCheck=session['diffCheck'],autosubmitCheck=session['autosubmitCheck']))
    else:
        getMembers()
        # print(dict(request.headers))
        # print("HELLO")
        # print(dict(request.headers))
        # app.logger.info(dict(request.headers))
        # app.logger.info(dict(request.headers))
        
        
        defaults = defaultDateTime(**args)
        found_user = users.query.filter_by(username=session['authentikUserName']).first()
        if found_user:
            # print(found_user.name,found_user.username)
            found_alert = dbalerts.query.filter_by(username=found_user.username).all()
            if found_alert:
                for x in found_alert:
                    # print(x.message,x.alerttype,x.acknowledged)
                    if x.acknowledged == False:
                        if '<br>' in str(x.message):
                            y = str(x.message)
                            y = y.split('<br>')
                            flash(y,x.alerttype)
                        else:
                            flash([x.message],x.alerttype)
                        x.acknowledged = True
                        db.session.commit()
        if args == '' and found_user.start != '':
            # User is newly created. Set defaults per defaults^\
            defaults['start']=found_user.start 
            defaults['stop']=found_user.stop 
            defaults['diffCheck']= found_user.diffCheck
        matchuser = found_user.username
        matchAutoSubmit = found_user.autosubmit
        # if 'username' in session:
        #     matchuser = session['username']
        #     matchAutoSubmit = session['autosubmitCheck']
        #     defaults['start'] = session['startTime']
        #     defaults['stop'] = session['stopTime']
        #     defaults['diffCheck'] = session['diffCheck']
        # else:
            # matchuser = authentikName
            # matchAutoSubmit = 'off'
            # found_user = users.query.filter_by(name=session['authentikName']).first()
            # found_user.autosubmit = session['autosubmitCheck']
            # db.session.commit()
            
        checkMatch(check="username",formType=userForm,authentikName=found_user.name,**args)
        # defaults = {'start':'07:00','stop':'16:00','endDate':yesterday,'startDate':yesterday,'diffCheck':'off'}
        return render_template("index.html",form=userForm,today=today,authentikName=matchuser,autosubmitCheck=matchAutoSubmit,**defaults)
        # return render_template("index.html",form=userForm,defaultDateStart=yesterday,defaultDateEnd=yesterday,defaultTimeStart=timeStart,defaultTimeEnd=timeEnd,today=today) #,webTxt = jsonTxt



@app.route("/faq")
def faq():
    return render_template("faq.html")

@app.route("/autosubmit",methods = ["POST","GET"])
def autosubmit():
    if request.method == "POST":
        found_user = users.query.filter_by(username=session['authentikUserName']).first()
        session.permanent = True
        try:
            # autosubmitPost = autosubmitCheck
            # session['autosubmitCheck'] = autosubmitCheck
            # autosubmitPost = args['autosubmitCheck']
            # autosubmitPost = request.form["autosubmitCheck"]
            if found_user.start == '':
                flash(['Missing data entries! Please submit a time entry above at least once before trying to enable Autosubmit.'],'alert-danger')
                return redirect(url_for("index"))
            else:
                session['autosubmitCheck'] = request.form["autosubmitCheck"]
                flash(['Autosubmit enabled!'],'alert-success')
        except:
            # autosubmitPost = 'off'
            session['autosubmitCheck'] = 'off'
            flash(['Autosubmit disabled!'],'alert-warning')
        found_user.autosubmit = session['autosubmitCheck']
        db.session.commit()
        	
    return redirect(url_for("index"))
    # else:
    #     return redirect(url_for("index"))

@app.route("/user")
def user():
    today = date.today()
    args = request.args
    tmpstart = datetime.strptime(args["startDate"],'%Y-%m-%d').date()
    tmpend = datetime.strptime(args["endDate"],'%Y-%m-%d').date()
    if args["username"] == "None":
        noUsername = ['Please select a name from the drop down list.']
        flash(noUsername,'alert-danger')
    elif tmpstart > tmpend:
        badDate = ["Start date can't be after end date."]
        flash(badDate,'alert-danger')
    elif tmpend > today:
        badDate = ["End date can't be after today."]
        flash(badDate,'alert-danger')
    elif args["start"] > args["stop"]:
        badTime = ["Start time can't be after end time."]
        flash(badTime,'alert-danger')
    else:
        # pass
        found_user = users.query.filter_by(username=session['authentikUserName']).first()
        found_user.start = args["start"]
        found_user.stop = args["stop"]
        found_user.diffCheck = args['diffCheck']
        db.session.commit()
        main(**args)
    return  redirect(url_for("index",username=args["username"],startDate=args["startDate"],endDate=args["endDate"],start=args["start"],stop=args["stop"],diffCheck=args['diffCheck']))


def print_date_time():
    with app.app_context():
        #print(datetime.now(tz=pytz.timezone("America/Los_Angeles")).strftime('[%Y-%b-%d %H:%M:%S]'))
        submit_user = users.query.filter_by(autosubmit='on').all()
        for x in submit_user:
            today = datetime.now(tz=pytz.timezone("America/Los_Angeles"))
            today = str(today.date())
            print(f'Initiating Autosubmit for: {x.name} on {today}')
            autoArgs = {'username':x.name,'start':x.start,'stop':x.stop,'diffCheck':x.diffCheck,'startDate':today,'endDate':today,'autosubmit':1}
            main(**autoArgs)


scheduler = BackgroundScheduler(timezone='US/Pacific')
scheduler.add_job(func=print_date_time, trigger="cron", day_of_week='mon-fri', hour=17)
# scheduler.add_job(func=print_date_time, trigger="cron", day_of_week='mon-fri', minute='*/2')



if __name__ == "__main__":
    # app.run(debug=True, host="0.0.0.0", port = 80)
    getMembers()
    # serve(TransLogger(app,setup_console_handler=False), listen='*:80')
    with app.app_context():
        db.create_all()
        
    scheduler.start()
    # print_date_time()
    serve(app, listen='*:80')
