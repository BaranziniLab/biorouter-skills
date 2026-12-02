# Copyright 2026 Baranzini Lab, University of California, San Francisco
# SPDX-License-Identifier: Apache-2.0
#
# Part of the clinical-text-deidentification skill for Biorouter.
"""
Word lists for the English name and place detector. Written for this skill from
general knowledge of common given names, family names and US cities; no list was
copied from a package or a dataset. They are small on purpose: a list can only
find the names it holds, and references/coverage.md reports the recall measured
on invented notes for names the list holds and for names it does not.

Family names that are also ordinary words or the names of diseases, drugs or
devices (Brown, Green, Wilson's disease, Foley) are left out of LAST, because a
capitalised word in a clinical note is more often the thing than a person.
Given names that are ordinary words (Mark, Will, Rose) sit in AMBIGUOUS_FIRST
and count only beside a title, a label, another name word or a relationship.

Nothing here prints, reads files or uses the network.
"""

from __future__ import annotations


def _words(text: str) -> frozenset[str]:
    return frozenset(w.casefold() for w in text.split())


FIRST = _words("""
james john robert michael william david richard joseph thomas charles christopher daniel matthew anthony
donald steven paul andrew joshua kenneth kevin brian george timothy ronald edward jason jeffrey ryan jacob
gary nicholas eric jonathan stephen larry justin scott brandon benjamin samuel gregory alexander patrick
raymond jack dennis jerry tyler aaron jose adam nathan henry douglas zachary peter kyle walter ethan jeremy
harold keith christian roger noah gerald carl terry sean austin arthur lawrence jesse dylan bryan joe jordan
billy bruce albert willie gabriel logan alan juan wayne roy ralph randy eugene vincent russell elijah louis
bobby philip johnny
mary patricia jennifer linda elizabeth barbara susan jessica sarah karen lisa nancy betty margaret sandra
ashley kimberly emily donna michelle carol amanda dorothy melissa deborah stephanie rebecca sharon laura
cynthia kathleen amy angela shirley anna brenda pamela nicole emma samantha katherine christine debra
rachel catherine carolyn janet ruth maria heather diane julie joyce victoria olivia kelly
christina lauren joan evelyn judith megan cheryl andrea hannah martha jacqueline frances gloria ann teresa
kathryn sara janice jean alice madison doris abigail julia judy denise amber marilyn beverly danielle
theresa sophia marie diana brittany natalie isabella charlotte rose alexis kayla
miguel carlos luis jorge pedro pablo diego fernando ricardo alejandro manuel javier rafael sergio eduardo
roberto francisco antonio mario oscar hector raul ramon enrique arturo andres guillermo alberto salvador
carmen rosa guadalupe lupe lucia marisol esperanza yolanda graciela veronica monica adriana alejandra
beatriz claudia daniela elena gabriela leticia luz mercedes norma rocio silvia ximena
wei li ming jun xin yan jing lei hui chen fang hong yong tao jie lin xiu mei yuki hiroshi takeshi kenji
akira haruto sakura keiko yoko minh anh thuy nguyen linh trang hoa lan thao phuong duc tuan hung
jin hyun soo min seung jae young sung hye eun ji thi woo
raj rahul amit sanjay vijay anil sunil arun ravi deepak ashok priya anjali pooja neha sunita sita lakshmi
divya kavita meera rohan arjun vikram sandeep rajesh suresh mohan krishna gopal
ahmed mohammed muhammad ali omar hassan hussein ibrahim khalid yusuf mustafa tariq fatima aisha zainab
layla amina noor mariam samira leila nadia
kwame kofi ama abena chidi chinedu ngozi amara adebayo oluwaseun folake tunde
tyrone darnell latoya shanice tamika keisha jamal malik deshawn andre marcus terrell lamar
ivan dmitri sergei alexei vladimir natasha olga tatiana svetlana irina elena yelena
giovanni giuseppe luca marco matteo paolo francesca giulia chiara elena
pierre jean jacques francois michel henri marcel claire nathalie monique
hans klaus wolfgang jurgen dieter heinz ingrid greta helga petra sabine
mateo santiago sebastian emiliano leonardo
liam mason oliver elijah lucas noah henry owen caleb isaac wyatt leo hunter connor landon
ella avery grace chloe lily aria zoe penelope layla riley nora scarlett hazel violet aurora
bethany cassandra courtney crystal erica erin felicia gina heidi holly jenna jill kara kristen krista
lindsay marcia melanie miranda monica paige rhonda tammy tiffany tracy vanessa wendy yvonne
barry brent brett cameron chad clifford curtis darren derek dustin earl glenn grant howard ian jared
jeff jerome kirk lance leon lonnie marvin neil norman randall rodney shane stanley todd travis trevor
victor warren wesley
""")

# Given names that are also ordinary words, months, places or short names of things. They count
# only beside a title, a label, a relationship word or another name word.
AMBIGUOUS_FIRST = _words("""
mark will may june april august rose grace hope faith joy dawn summer autumn eve iris ivy ruby pearl
jade amber crystal holly heather violet lily daisy rose chase miles bill art pat sue ray jack frank
max dean rob case guy chance dale drew earl glen grant kirk lance neil rich ross scott tom bob don
jan jim ben sam tim dan ted ed al ron
""")

LAST = _words("""
smith johnson williams jones garcia miller davis rodriguez martinez hernandez lopez gonzalez wilson
anderson thomas taylor moore jackson martin lee perez thompson white harris sanchez clark ramirez lewis
robinson walker young allen king wright scott torres nguyen hill flores green adams nelson baker hall
rivera campbell mitchell carter roberts gomez phillips evans turner diaz parker cruz edwards collins
reyes stewart morris morales murphy cook rogers gutierrez ortiz morgan cooper peterson bailey reed kelly
howard ramos kim cox ward richardson watson brooks chavez wood james bennett gray mendoza ruiz hughes
price alvarez castillo sanders patel myers long ross foster jimenez powell jenkins perry russell sullivan
bell coleman butler henderson barnes gonzales fisher vasquez simmons romero jordan patterson alexander
hamilton graham reynolds griffin wallace moreno west cole hayes bryant herrera gibson ellis tran medina
aguilar stevens murray ford castro marshall owens harrison fernandez mcdonald woods washington kennedy
wells vargas henry chen freeman webb tucker guzman burns crawford olson simpson porter hunter gordon
mendez silva shaw snyder mason dixon munoz hunt hicks holmes palmer wagner black robertson boyd rose
stone salazar fox warren mills meyer rice schmidt garza daniels ferguson nichols stephens soto weaver
ryan gardner payne grant dunn kelley spencer hawkins arnold pierce vazquez hansen peters santos hart
bradley knight elliott cunningham duncan armstrong hudson carroll lane riley andrews alvarado ray
delgado berry perkins hoffman johnston matthews pena richards contreras willis carpenter lawrence sandoval
guerrero george chapman rios estrada ortega watkins greene nunez wheeler valdez harper burke larson
santiago maldonado morrison franklin carlson austin dominguez carr lawson jacobs obrien lynch singh vega
bishop montgomery oliver jensen harvey williamson gilbert dean sims espinoza howell li wong reid hanson
le mccoy garrett burton fuller wang weber welch rojas lucas marquez fields park yang little banks padilla
day walsh bowman schultz luna fowler mejia davidson acosta brewer may holland juarez newman pearson curtis
cortez douglas schneider joseph barrett navarro figueroa keller avila wade molina stanley hopkins campos
barnett bates chambers caldwell beck lambert miranda byrd craig ayala lowe frazier powers neal leonard
gregory carrillo sutton fleming rhodes shelton schwartz norris jennings watts duran walters cohen mcdaniel
moran parks steele vaughn becker holt deleon barker terry hale leon hail benson haynes horton miles lyons
pham graves
zhang liu huang zhao wu zhou xu sun ma zhu hu guo he gao lin luo zheng liang xie tang han cao deng xiao
feng zeng cheng cai peng pan yuan lu su jiang ding wei ye du ren shen yao lu fan jin tian
choi jung kang cho yoon jang lim han shin seo kwon hwang ahn song yoo hong
tanaka suzuki takahashi watanabe ito yamamoto nakamura kobayashi saito kato yoshida yamada sasaki
nguyen tran pham hoang huynh phan vu vo dang bui
sharma verma gupta mehta shah reddy rao nair iyer kapoor malhotra banerjee chatterjee mukherjee das ghosh
khan ahmed hussain hassan mahmoud rahman siddiqui abbas farooq
okafor adeyemi nwosu okonkwo mensah owusu boateng abdi osei
rossi russo ferrari esposito bianchi romano colombo ricci marino greco bruno gallo conti costa giordano
mancini rizzo lombardi moretti
muller schmidt schneider fischer wagner becker hoffmann koch richter klein wolf neumann
dubois moreau laurent lefebvre leroy roux david bertrand morel fournier girard bonnet dupont lambert
kowalski nowak kowalczyk wisniewski ivanov petrov sidorov smirnov kuznetsov popov volkov novak horvat
silverman goldberg friedman katz levy rosenberg shapiro kaplan
oconnor obrien omalley oreilly odonnell mcarthur mcbride macleod
""")

# Words that follow or precede a name in clinical prose and are never part of one.
NOT_PART_OF_A_NAME = _words("""
the this that these those and but for with from into onto over under after before during without
patient patients pt page pages admitted discharged seen signed signature dear sir madam doctor nurse
clinic hospital department center centre health medical report reports summary history plan note notes
letter referral consent form forms sunday saturday friday thursday wednesday tuesday monday december november october september august july
june may april march february january today tomorrow yesterday
mr mrs ms mx dr prof miss mrn dob ssn id tel fax phone email address account acct age sex gender male
female room bed unit ward floor suite apt was is has had presents presented reports reported states
stated denies denied complains complained says said notes noted reviewed evaluated examined diagnosed
treated referred returns returned follows followed who whose she he her his their they them
""")

# Capitalised words that follow "patient" or "pt" in a heading or a phrase and are not a name.
HEADING_WORDS = _words("""
education history information status safety care identification demographics instructions portal
satisfaction transport transfer name id number record chart summary assessment plan problem list
medications allergies vitals exam examination notes note visit encounter admission discharge
consent rights history progress outcome outcomes population cohort sample samples group groups
registry registration scheduling schedule access navigator advocate relations experience
""")

# Titles and roles that put the next capitalised words in the name slot.
TITLES = ("Mr", "Mrs", "Ms", "Mx", "Miss", "Dr", "Prof", "Professor", "Nurse", "Sr", "Sister", "Rev",
          "Father", "Fr", "Pastor", "Rabbi", "Imam", "Sgt", "Capt", "Judge", "Officer", "Deputy")

US_STATE_CODES = frozenset("""
AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH
OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC PR
""".split())

# Places smaller than a state that a note may name: the larger US cities, towns around the
# UCSF catchment, and a few well known elsewhere. A place the list lacks is found only by a
# street or "City, ST" pattern or by the person's terms file.
CITIES = frozenset(c.casefold() for c in [
    "New York", "Los Angeles", "Chicago", "Houston", "Phoenix", "Philadelphia", "San Antonio", "San Diego",
    "Dallas", "San Jose", "Austin", "Jacksonville", "Fort Worth", "Columbus", "Charlotte", "San Francisco",
    "Indianapolis", "Seattle", "Denver", "Washington", "Boston", "El Paso", "Nashville", "Detroit",
    "Oklahoma City", "Portland", "Las Vegas", "Memphis", "Louisville", "Baltimore", "Milwaukee",
    "Albuquerque", "Tucson", "Fresno", "Sacramento", "Kansas City", "Mesa", "Atlanta", "Omaha",
    "Colorado Springs", "Raleigh", "Miami", "Long Beach", "Virginia Beach", "Oakland", "Minneapolis",
    "Tulsa", "Tampa", "Arlington", "New Orleans", "Wichita", "Cleveland", "Bakersfield", "Aurora",
    "Anaheim", "Honolulu", "Santa Ana", "Riverside", "Corpus Christi", "Lexington", "Stockton",
    "St. Louis", "Saint Louis", "Pittsburgh", "Cincinnati", "Anchorage", "Greensboro", "Plano", "Newark",
    "Henderson", "Lincoln", "Orlando", "Irvine", "Toledo", "Jersey City", "Chula Vista", "Durham",
    "Fort Wayne", "St. Paul", "Saint Paul", "Chandler", "Madison", "Lubbock", "Scottsdale", "Reno",
    "Buffalo", "Gilbert", "Glendale", "Winston-Salem", "Chesapeake", "Norfolk", "Fremont", "Garland",
    "Irving", "Hialeah", "Richmond", "Boise", "Spokane", "Baton Rouge", "Tacoma", "San Bernardino",
    "Modesto", "Fontana", "Des Moines", "Moreno Valley", "Santa Clarita", "Fayetteville", "Birmingham",
    "Oxnard", "Rochester", "Port St. Lucie", "Grand Rapids", "Huntsville", "Salt Lake City", "Frisco",
    "Yonkers", "Amarillo", "Huntington Beach", "McKinney", "Montgomery", "Akron", "Little Rock",
    "Augusta", "Grand Prairie", "Billings", "Cape Coral", "Sioux Falls", "Shreveport", "Mobile",
    "Vancouver", "Tempe", "Overland Park", "Brownsville", "Providence", "Knoxville", "Worcester",
    "Santa Rosa", "Oceanside", "Salem", "Chattanooga", "Eugene", "Elk Grove", "Peoria", "Springfield",
    "Hartford", "New Haven", "Berkeley", "Palo Alto", "Mountain View", "Sunnyvale", "Santa Clara",
    "Redwood City", "San Mateo", "Daly City", "South San Francisco", "Burlingame", "Walnut Creek",
    "Concord", "Hayward", "Richmond", "San Rafael", "Novato", "Petaluma", "Napa", "Vallejo", "Fairfield",
    "Vacaville", "Davis", "Santa Cruz", "Monterey", "Salinas", "Pleasanton", "Livermore", "Alameda",
    "San Leandro", "Cupertino", "Los Altos", "Menlo Park", "Pacifica", "Half Moon Bay", "Sausalito",
    "Mill Valley", "Tiburon", "Albany", "Emeryville", "El Cerrito", "Pasadena", "Santa Monica",
    "Burbank", "Torrance", "Pomona", "Ontario", "Escondido", "Carlsbad", "Thousand Oaks",
    "Cambridge", "Somerville", "Brookline", "Quincy", "Evanston", "Ann Arbor", "Boulder", "Tallahassee",
    "Gainesville", "Savannah", "Charleston", "Burlington", "Manchester", "Albany", "Syracuse",
    "Toronto", "Montreal", "London", "Paris", "Mexico City", "Guadalajara", "Tijuana", "Manila",
    "Delhi", "Mumbai", "Beijing", "Shanghai", "Seoul", "Tokyo", "Hanoi", "Saigon", "Lagos", "Cairo",
])
