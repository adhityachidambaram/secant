import sys; sys.path.insert(0,'/tmp/w')
from wire import *
import wire
def overview():
    h=760; c=C(h); c.text(40,30,'Secant: 5 dashboards, and what went into each',24,True); c.text(40,66,'Old dashboard names from the list of 15 are in brackets. Grey boxes only: colours, shapes and style are yours.',14,False,'#5f6368')
    data=[('Command Center','Opens after sign-in',['Overview (01 Command Center)']),
     ('Monitoring','What are my servers doing?',['Server map (02 Infrastructure Universe)','Live signals (03 Signal Observatory)','Connections (12 Integration Center)']),
     ('Investigations','What went wrong, and why?',['Hand in (04 Universal Intake)','All incidents (06 Incident Tracking)','One incident:','War Room (07)','Breakdown (05 Decomposition)','Causal graph (08)','Evidence','Replay (09 Replay Lab)']),
     ('Fix and Approve','What do we do about it?',['Repair plans (10 Remediation Studio)','Approvals (11 Approval Chamber)']),
     ('Proof and Admin','Can I trust it, and who did what?',['Benchmarks (15 Benchmark Lab)','Playbooks','People (13 Users)','Audit log (14 Audit and Security)'])]
    w=(W-80-4*14)/5
    for i,(n,q,its) in enumerate(data):
        x=40+i*(w+14); c.rect(x,112,w,410,'#fff','#5f6368',10,1.6); c.text(x+14,126,f'{i+1}. {n}',16.5,True); c.text(x+14,152,q,12.2,False,'#5f6368'); y=186
        for t in its:
            ind=16 if n=='Investigations' and its.index(t)>2 else 0
            ls=c.wrap(t,12.5,w-48-ind); c.rect(x+12+ind,y,w-24-ind,14+17*len(ls),'#f1f3f4' if t[-1]!=':' else '#fff',None,6)
            for j,l in enumerate(ls): c.text(x+22+ind,y+7+17*j,l,12.5,t[-1]==':')
            y+=22+17*len(ls)
        assert y<522,(n,y)
    c.text(40,546,'The way a person walks through it',16,True)
    steps=['A signal or a handed-in file','Investigation runs','War Room shows the cause','Repair plan','A person approves','Check the fix'];x=40;sw=(W-80-5*26)/6
    for i,s in enumerate(steps):
        c.rect(x,580,sw,52,'#fff','#80868b',8); c.text(x+sw/2-c.tw(s,12.5,True)/2,598,s,12.5,True)
        if i<5: c.line(x+sw+3,606,x+sw+23,606,'#5f6368',2)
        x+=sw+26
    c.text(40,662,'On every page: menu on the left, search and bell on top, light and dark, and a clear mark when the data is made up for a demo.',13,False,'#3c4043')
    c.text(40,686,'On a phone: the menu folds away, boxes stand under each other in the order you see here, from left to right and top to bottom.',13,False,'#3c4043')
    c.text(40,710,'Every page also needs an empty state (nothing here yet), a loading state and an error state with "Try again".',13,False,'#3c4043')
    PAGES.append(('0-overview',c.save('0-overview')))
overview()
screen('1-command-center',0,0,[
 (300,[(12,('3D core and islands',['The 3D core in the middle, the other four dashboards and your servers around it. Each island shows its real state and is a link. It turns faster while an investigation runs.'],'core'))]),
 (84,[(12,('Five numbers in a row, each a link',['Critical and open  |  Signals open on servers  |  Waiting for a decision  |  Investigations under way  |  Repaired and checked']))]),
 (190,[(7,('Newest incident',['Number, headline, severity, how sure','Reported number against the ledger, with a small chart'],'chart',['Open the War Room'])),(5,('Try it, or start here',['Demo: four faults to break in the sample company','Real use: how to connect your first project'],None,['Break something','Hand in files']))]),
 (170,[(12,('Waiting for a decision',['Up to 5 incidents: number, headline, severity, how sure, owner, age'],'table'))]),
 (210,[(7,('Activity',['Latest runs and incidents, newest first'],'list')),(5,[(1,('Diagnostic outcomes',['Counts by result: cause named, lead only, nothing wrong'],'bars')),(1,('Platform status',['Service, database, projects and their last check']))])])],
 'Dashboard 1 of 5. Below these: "Recently decided", the same table as "Waiting for a decision".')
screen('2a-monitoring-server-map',1,0,[
 (62,[(12,('State counts and filters in one row: Healthy, Unusual, Silent, No reading yet  |  Kind  |  State',[],None))]),
 (380,[(8,('3D map of the servers',['Click a server to open it. Arrows go from the one that needs to the one that is needed.','Slider under the map: go back in time, up to 1 day'],'map',['Add a server'])),(4,('Chosen server',['Name, kind, state, last reading','Open signals','What it needs, and what needs it','What a fault here can reach (blast radius)'],'chart',['Open its signals']))]),
 (190,[(12,('The same as a list',['Server, state, kind, needs, a fault here reaches'],'table'))])],
 'Dashboard 2 of 5, first tab. The box on the right only shows when a server is chosen.')
screen('2b-monitoring-live-signals',1,1,[
 (170,[(12,('Open signals',['Server, what is unusual, since when, how it was noticed. A button on each row starts an investigation.'],'list',['Investigate']))]),
 (390,[(3,('Servers',['Name, live or silent, open signals'],'list',['Add a server'])),(9,('Readings of the chosen server',['Up to 12 small charts: processor, memory, disk, traffic, errors, answer time and more. Each shows its usual level and its limit.','Switch: 1 hour, 6 hours, 1 day'],'chart'))]),
 (120,[(6,('Earlier signals',['Closed signals, with how long they lasted'],'table')),(6,('How signals are noticed',['Over a limit, out of the usual range, filling up, silent']))])],
 'Dashboard 2 of 5, second tab.')
screen('2c-monitoring-connections',1,2,[
 (230,[(6,('Servers',['Name, kind, last reading, key made on','Settings: note, what it needs, new key, remove'],'table',['Add a server'])),(6,('Data projects',['Name, last check, result, next check'],'table',['Check now']))]),
 (200,[(7,('Add a server: what the window shows',['Name, kind, note','Then a start command with a key, shown once','Then: "Waiting for the first reading"'],'code')),(5,('What the collector may do',['Only sends readings, takes no orders','The key works for one server only']))])],
 'Dashboard 2 of 5, third tab. This page is new. Its parts exist today, but in other places.')
screen('3a-investigations-hand-in',2,0,[
 (400,[(7,('Files',['Logs, tables, code changes, settings, ZIP. Up to 200 MB a file, 500 MB together.'],'drop',['Choose files','Choose a folder'])),(5,('What happened, in your own words',['Not needed when the files say it'],'area',['Investigate']))]),
 (180,[(12,('Files handed in',['Name, size, kind, a mark if it can\'t be read or is a double, a button to take it out'],'table'))]),
 (150,[(4,('While it runs: stages',['Reads, finds suspects, tests, verdict'])),(8,('While it runs: steps',['Each step as it happens, with the seconds since the start'],'list',['Open the War Room']))])],
 'Dashboard 3 of 5, first tab. The last row takes the place of the page once "Investigate" is pressed.')
screen('3b-investigations-all-incidents',2,1,[
 (62,[(12,('Filters in one row: All, Waiting, Open, Done  |  Search  |  Severity  |  Owner  |  Order',[],None))]),
 (420,[(12,('Incidents',['Number, headline, severity, how sure, status, owner, when. A click opens the War Room.'],'table'))])],
 'Dashboard 3 of 5, second tab.')
screen('3c-investigations-war-room',2,2,[
 (112,[(12,('Headline: what went wrong and the most likely cause',['How sure: high, medium or low, and why','Stages of the investigation in one line']))]),
 (230,[(7,('The experiment',['The report rebuilt with each suspect taken out. The number that comes back shows the cause.'],'bars',['Open Replay'])),(5,('The abnormal signal',['Reported number, ledger number, difference'],'chart'))]),
 (220,[(7,('Causal verdict',['What supports it','What speaks against it, or limits it','Why it is not one of the others'],'list')),(5,('Recommended action',['The repair in one sentence, its risk','What to leave alone'],None,['Show the patch','Review and decide']))]),
 (120,[(12,('How the fault travelled',['From the change, through each step, to the report'],'graph'))]),
 (190,[(12,('Suspects, all through the same tests',['One row for each suspect, one column for each test, with the reason in each cell'],'table'))]),
 (170,[(6,('How the investigation went',['Steps and times'],'list')),(6,('What happened on the platform',['Changes and events, in order'],'list'))]),
 (150,[(4,('Open questions',['What isn\'t known, and what would settle it'])),(4,('People and links',['Owner, comments, linked incidents'],None,['Comment'])),(4,('Records',['Versions, files read, trace'],None,['Export']))])],
 'Dashboard 3 of 5, third tab: the most important page. After a repair, a box "After the repair" with "Check the fix" comes under the verdict.',sub=0)
screen('3d-investigations-breakdown',2,2,[
 (180,[(12,('Files',['Every file: what it is, what was read from it, what could not be read'],'table'))]),
 (230,[(7,('What happened, in order',['Time line of all events, with file and line beside each'],'list')),(5,('Parts',['Services, tables, jobs and what ties them together'],'graph'))]),
 (170,[(7,('Readings out of their range',['Part, measure, usual, now'],'table')),(5,('What the evidence leaves open',['Missing files, gaps in time, assumptions']))])],
 'Dashboard 3 of 5, inside one incident.',sub=1)
screen('3e-investigations-causal-graph',2,2,[
 (62,[(12,('Switches in one row: Suspects that matter, All suspects, None  |  All steps',[],None))]),
 (430,[(8,('Causal graph',['Tables, jobs, services and changes. Seen links and assumed links look different.','The cause and the way of the fault stand out'],'graph')),(4,('Chosen box',['What was measured there','Which tests touched it','Which records back it'],'list',['Open the evidence']))])],
 'Dashboard 3 of 5, inside one incident.',sub=2)
screen('3f-investigations-evidence',2,2,[
 (62,[(12,('Filters in one row: Search  |  All, Cited, Platform, Secant  |  Kind  |  Suspect  |  Order',[],None))]),
 (430,[(6,('Records',['Number, first line, kind, time, and whether the verdict cites it'],'list')),(6,('Chosen record',['What the verdict cites it for','The suspect it belongs to, with its tests','The record itself: text, table or chart'],'code'))])],
 'Dashboard 3 of 5, inside one incident.',sub=3)
screen('3g-investigations-replay',2,2,[
 (74,[(12,('The copy it ran on',['Day, tables, rows, time taken']))]),
 (190,[(12,('The experiments',['One bar for each suspect taken out, with a line where the ledger stands. Click one to see it.'],'bars'))]),
 (230,[(4,('Chosen experiment',['What was taken out, and what it proves','Number before and after'])),(4,('As it runs in production',['The query'],'code')),(4,('As it was replayed on the copy',['The changed query, differences marked'],'code'))]),
 (170,[(6,('Every combination, weighed',['Two or three suspects taken out together'],'table')),(6,('If less had been known',['The answer again with one source left out each time'],'table',['Ask again']))])],
 'Dashboard 3 of 5, inside one incident.',sub=4)
screen('4a-fix-repair-plans',3,0,[
 (70,[(12,('Where this repair stands: Proposed, Approved, Carried out by a person, Checked',[],None))]),
 (400,[(3,('Recommendations',['Open and closed'],'list')),(5,('Proposed repair',['Steps in order, for the engineer','The patch'],'code',['Copy the patch','Go to approval'])),(4,[(1.1,('Expected outcome',['Reported now, repaired, ledger'],'bars')),(1,('Risks',['Risk level and reasons','Leave alone: tested and innocent'])),(.8,('How to take it back',['The way back, step by step']))])]),
 (150,[(6,('How to tell that it worked',['The checks Secant runs after the repair'],'list')),(6,('After the repair',['Fixed or not fixed yet, each check with its result'],'list',['Check the fix']))])],
 'Dashboard 4 of 5, first tab. Secant never carries out a repair. The page has to say so.')
screen('4b-fix-approvals',3,1,[
 (500,[(3,('Incidents to decide on',['Waiting, most severe first','Decided'],'list')),(5,('What you would approve',['Headline, cause, how sure','The plan, word for word','Risks and consequences'],'list',['Read the full plan'])),(4,[(1,('1. Open the evidence',['Records that have to be opened first. The button stays locked until then.'],'list')),(1.25,('2. Decide',['Approve, Reject, or Send back with a question','A reason is required'],'form',['Sign the decision']))])]),
 (110,[(12,('Earlier decisions',['Who, when, what, reason. They can never be changed.'],'table'))])],
 'Dashboard 4 of 5, second tab. Only an approver can sign.')
screen('5a-proof-benchmarks',4,0,[
 (62,[(12,('Switch in one row: Incidents we built, Failures from others, Compare, Alarms and speed',[],None))]),
 (70,[(12,('Three facts: seed of the incidents  |  engine that was measured  |  tests passed and failed',[],None))]),
 (240,[(7,('How often it is right',['Right, wrong, held back, by kind of incident'],'bars')),(5,('How far its confidence can be trusted',['Said sure against really right'],'chart'))]),
 (170,[(6,('By group',['Kind of failure, cases, right'],'table')),(6,('How to read these numbers',['Where the cases come from','What they do not prove']))])],
 'Dashboard 5 of 5, first tab. Numbers come from result files, so leave room for them and write none into the design.')
screen('5b-proof-playbooks',4,1,[
 (100,[(12,('Search playbooks and past incidents',['Examples to click: schema change, permission denied, duplicate rows, quota exceeded, late data']))]),
 (360,[(12,('Matches',['Playbook or past incident, title, the lines that match'],'list'))])],
 'Dashboard 5 of 5, second tab.')
screen('5c-admin-people',4,2,[
 (400,[(8,('Accounts',['Name, role, open or closed, added on, close the account'],'table')),(4,('Add somebody',['Name, role, first password'],'form',['Add account']))])],
 'Dashboard 5 of 5, third tab. Only an admin sees it.')
screen('5d-admin-audit-log',4,3,[
 (74,[(12,('Is the log complete?',['Says whether any line was changed or taken out']))]),
 (400,[(12,('Lines',['Number, when, who, what, details, newest first'],'table',['Show older lines']))])],
 'Dashboard 5 of 5, fourth tab. Only an admin sees it.')
print('overflow',wire.over)
ims=[p[1] for p in PAGES]; ims[0].save('/tmp/w/out/secant-layouts.pdf',save_all=True,append_images=ims[1:],resolution=110)
print(len(ims),[i.size for i in ims][:4])
