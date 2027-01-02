#!/usr/bin/env python3
"""Build employers.json for the Employee section of Bullseye.

One row = one named employer whose address was read off a source that publishes it.
The source URL travels with the row, so any address can be re-checked later.
Nothing here is inferred: a row exists because a page said where that employer is.
A tower or pocket whose tenants could not be named one by one is a cluster row,
marked as one, rather than filled with guesses.
"""
import json, math, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from station_names import CANONICAL, canon, alias_text

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SECTORS = [
    ("sales-and-call-centres", "Sales and call centres",
     "Sales branches, call centres, BPO delivery floors, tele-sales and customer service."),
    ("hospital-and-diagnostics", "Hospitals and diagnostics", "Nursing, wards, theatres, labs, imaging, front desk."),
    ("hotel", "Hotels", "Front office, housekeeping, kitchens, banquets."),
    ("salon", "Salons and barbershops", "Makeup, beauty, hair, skin, nails, grooming."),
    ("spa", "Spas and wellness", "Therapy rooms, reception, retail."),
    ("bakery", "Bakeries", "Production, counter, cake decoration."),
    ("restaurant-and-kitchen", "Restaurants and kitchens", "Kitchen, service, bar, floor."),
    ("media-and-broadcast", "Media and broadcast", "Newsroom, studio floor, production control."),
    ("studio-and-production", "Studios and production", "Shoot floors, post, audio, sets."),
    ("theatre", "Theatre and performing arts", "Stage, light, sound, front of house."),
    ("tattoo-studio", "Tattoo studios", "Artists, piercers, front desk. Most Delhi studios publish only an Instagram page, so a studio appears here only when it publishes a street address."),
    ("travel-and-airline", "Travel and airlines", "Cabin crew and flight attendant, ticketing, city offices. Delhi-proper holds few airline city offices: most sit at the airport or across the NCR border, so this list is short by fact, not by omission."),
    ("retail-and-mall", "Retail and malls", "Stores, mall operations, visual merchandising."),
    ("corporate-office", "Corporate offices", "Head offices and registered offices."),
    ("education-and-training", "Education and training", "Colleges, universities, institutes."),
]

# (station, sector, name, address, source, note)
ROWS = [
    # ---- Patel Chowk
    ("Patel Chowk", "hotel", "The Park, New Delhi",
     "15 Parliament Street, New Delhi 110001",
     "https://www.theparkhotels.com/new-delhi/", ""),
    ("Patel Chowk", "travel-and-airline", "Air India (Airlines House)",
     "Airlines House, 113 Gurudwara Rakabganj Road, New Delhi 110001",
     "https://find-and-update.company-information.service.gov.uk/company/FC028304",
     "Air India's Delhi city office. Not the registered office: airindia.com gives the registered office as Block-4, Vatika One on One, Sector-16, NH-48, Gurugram HR 122007."),
    ("Patel Chowk", "media-and-broadcast", "All India Radio (Akashvani Bhawan)",
     "Akashvani Bhawan, Parliament Street, New Delhi 110001",
     "https://cstore.prasarbharati.org/contact/", ""),

    # ---- Janpath
    ("Janpath", "hotel", "The Imperial",
     "Janpath Lane, Connaught Place, New Delhi 110001",
     "https://www.theimperialindia.com/contact-us", ""),
    ("Janpath", "hotel", "Le Meridien New Delhi",
     "Windsor Place, Janpath, New Delhi 110001",
     "https://hotelassociationofindia.com/pdf/New%20Delhi/Le%20Meridien%20New%20Delhi.pdf", ""),

    # ---- Shivaji Stadium
    ("Shivaji Stadium", "hotel", "Shangri-La Eros New Delhi",
     "19 Ashoka Road, Connaught Place, New Delhi 110001",
     "https://www.shangri-la.com/newdelhi/erosshangrila/about/map-directions/", ""),

    # ---- Rajiv Chowk
    ("Rajiv Chowk", "salon", "Lakme Salon, Connaught Place",
     "C-33, First Floor, Inner Circle, Connaught Place, New Delhi 110001",
     "https://city.webindia123.com/d-t/delhi/delhi/lakme-salon-connaught-place/62378/",
     "Directory listing; the salon's own locator was not readable at the time of the check."),
    ("Rajiv Chowk", "restaurant-and-kitchen", "SOCIAL, Connaught Place",
     "First Floor, The Colonnade, Plot 5, Middle Circle, Block B, Connaught Place, New Delhi 110001",
     "https://socialoffline.in/restaurant/connaught-place-social/", ""),

    # ---- Barakhambha Road
    ("Barakhambha Road", "hotel", "The LaLiT New Delhi",
     "Barakhamba Avenue, Connaught Place, New Delhi 110001",
     "https://www.thelalit.com/the-lalit-delhi/contact-us/", ""),
    ("Barakhambha Road", "media-and-broadcast", "The Statesman (Statesman House)",
     "Statesman House, 148 Barakhamba Road, New Delhi 110001",
     "https://www.thestatesman.com/contact-us", ""),
    ("Barakhambha Road", "media-and-broadcast", "Hindustan Times (HT House)",
     "Hindustan Times House, 18-20 Kasturba Gandhi Marg, New Delhi 110001",
     "https://www.hindustantimes.com/contact-us", ""),
    ("Barakhambha Road", "sales-and-call-centres", "EXL Service",
     "101-102, 1st Floor, New Delhi House, 27 Barakhamba Road, New Delhi 110001",
     "https://exlcares.exlservice.com/home/contact/connect-with-us", ""),

    # ---- Mandi House
    ("Mandi House", "theatre", "National School of Drama",
     "Bahawalpur House, 1 Bhagwandas Road, New Delhi 110001",
     "https://nsd.gov.in/delhi/index.php/contact-us/", ""),
    ("Mandi House", "theatre", "Shri Ram Centre for Performing Arts",
     "4 Safdar Hashmi Marg, Mandi House, New Delhi 110001",
     "https://www.srcpa.in/hbrs/uploads/03112022095625F002-Workshops.pdf", ""),
    ("Mandi House", "theatre", "Kamani Auditorium",
     "1 Copernicus Marg, New Delhi 110001",
     "https://www.kamaniauditorium.org/contact.html", ""),
    ("Mandi House", "theatre", "Little Theatre Group (LTG) Auditorium",
     "Copernicus Marg, Mandi House, New Delhi 110001",
     "https://www.ltgdelhi.org/contact", ""),
    ("Mandi House", "theatre", "Triveni Kala Sangam",
     "205 Tansen Marg, New Delhi 110001",
     "https://www.trivenikalasangam.org/contact", ""),
    ("Mandi House", "media-and-broadcast", "Doordarshan (Doordarshan Bhawan)",
     "Doordarshan Bhawan, Copernicus Marg, New Delhi 110001",
     "https://prasarbharati.gov.in/en/doordarshan-directorate/", ""),

    # ---- Jawaharlal Nehru Stadium (Lodhi Road offices)
    ("Jawaharlal Nehru Stadium", "corporate-office", "NTPC",
     "NTPC Bhawan, Scope Complex, 7 Institutional Area, Lodhi Road, New Delhi 110003",
     "https://www.ntpc.co.in/contact-us", ""),
    ("Jawaharlal Nehru Stadium", "corporate-office", "Steel Authority of India (SAIL)",
     "Ispat Bhawan, Lodhi Road, New Delhi 110003",
     "https://sail.co.in/en/corporate-office", ""),
    ("Jawaharlal Nehru Stadium", "corporate-office", "HUDCO",
     "HUDCO Bhawan, India Habitat Centre, Lodhi Road, New Delhi 110003",
     "https://www.hudco.org.in/contact-us", ""),
    ("Jawaharlal Nehru Stadium", "corporate-office", "NBCC (India)",
     "NBCC Bhawan, Lodhi Road, New Delhi 110003",
     "https://www.nbccindia.in/webEnglish/contactUs", ""),
    ("Jawaharlal Nehru Stadium", "theatre", "India Habitat Centre",
     "Lodhi Road, New Delhi 110003",
     "https://indiahabitat.org/Location_Layout", ""),

    # ---- Bhikaji Cama Place
    ("Bhikaji Cama Place", "corporate-office", "GAIL (India)",
     "GAIL Bhawan, 16 Bhikaiji Cama Place, R K Puram, New Delhi 110066",
     "https://www.gailonline.com/contact_us.html", ""),
    ("Bhikaji Cama Place", "corporate-office", "Engineers India (EIL)",
     "EI Bhawan, 1 Bhikaiji Cama Place, New Delhi 110066",
     "https://engineersindia.com/contact-us/", ""),

    # ---- Panchsheel Park
    ("Panchsheel Park", "corporate-office", "BHEL",
     "BHEL House, Siri Fort, New Delhi 110049",
     "https://www.bhel.com/contact-us", ""),

    # ---- Saket
    ("Saket", "hospital-and-diagnostics", "Max Super Speciality Hospital, Saket",
     "1-2 Press Enclave Road, Saket Institutional Area, Saket, New Delhi 110017",
     "https://www.maxhealthcare.in/contact-us", ""),
    ("Saket", "retail-and-mall", "Select Citywalk",
     "A-3, Saket District Centre, Sector 6, Pushp Vihar, New Delhi 110017",
     "https://www.delhitourism.com/attractions-siteseeing-places/select-citywalk", ""),
    ("Saket", "retail-and-mall", "DLF Place Saket",
     "A-4, District Centre, Press Enclave Road, Saket, New Delhi 110017",
     "https://www.jupiteryellowdetail.com/delhi_ncr/search-by-listings/shopping-mall-/saket-/dlf-place/371685.jws",
     "Directory listing."),
    ("Saket", "corporate-office", "IRCON International",
     "C-4, District Centre, Saket, New Delhi 110017",
     "https://ircon.org/contact-us", ""),

    # ---- A.I.I.M.S.
    ("A.I.I.M.S.", "hospital-and-diagnostics", "AIIMS",
     "Ansari Nagar, New Delhi 110029",
     "https://www.aiims.edu/index.php/en/aiims-contact-us", ""),
    ("A.I.I.M.S.", "hospital-and-diagnostics", "Safdarjung Hospital",
     "Ansari Nagar West, New Delhi 110029",
     "https://vmmc-sjh.mohfw.gov.in/safdarjung-hospital", ""),

    # ---- IIT Delhi
    ("IIT Delhi", "education-and-training", "Indian Institute of Technology Delhi",
     "Hauz Khas, New Delhi 110016",
     "https://home.iitd.ac.in/contact.php", ""),

    # ---- Vishwa Vidyalaya
    ("Vishwa Vidyalaya", "education-and-training", "Hansraj College",
     "Mahatma Hansraj Marg, Malkaganj, Delhi 110007",
     "https://www.hansrajcollege.ac.in/contact", ""),

    # ---- GTB Nagar
    ("GTB Nagar", "education-and-training", "Shri Ram College of Commerce",
     "Maurice Nagar, University of Delhi, Delhi 110007",
     "https://srcc.edu/contact-us", ""),

    # ---- Jamia Millia Islamia
    ("Jamia Millia Islamia", "education-and-training", "Jamia Millia Islamia",
     "Jamia Nagar, New Delhi 110025",
     "https://jmi.ac.in/Contactus/Contact-Us", ""),
    ("Jamia Millia Islamia", "hospital-and-diagnostics", "Holy Family Hospital",
     "Okhla Road, New Delhi 110025",
     "https://www.hfhdelhi.org/contact", ""),

    # ---- Kailash Colony
    ("Kailash Colony", "tattoo-studio", "Devil'z Tattooz",
     "M-37, 2nd Floor, Greater Kailash I, New Delhi 110048",
     "https://www.tattoosnewdelhi.com/contact-us/", ""),
    ("Kailash Colony", "salon", "Bblunt, Greater Kailash II",
     "M-42, Kiran Plaza, M-Block Market, Greater Kailash II, New Delhi 110048",
     "https://jupiteryellowdetail.com/search-by-listings/luxury-hair-salon-/greater-kailash-part-2-/b-blunt-salon/465831.jws",
     "Directory listing."),

    # ---- Lajpat Nagar
    ("Lajpat Nagar", "bakery", "Angels in My Kitchen",
     "C-49, Ground Floor, Main Road, Defence Colony, New Delhi 110024",
     "https://www.zomato.com/ncr/angels-in-my-kitchen-1-defence-colony-new-delhi", ""),

    # ---- Qutab Minar
    ("Qutab Minar", "restaurant-and-kitchen", "Olive Bar & Kitchen",
     "6-8 Kalka Das Marg, Ambawatta One, Mehrauli, New Delhi 110030",
     "https://www.zomato.com/ncr/olive-bar-kitchen-mehrauli-new-delhi", ""),

    # ---- Lal Quila
    ("Lal Quila", "restaurant-and-kitchen", "Karim's",
     "16 Gali Kababian, Jama Masjid, Old Delhi 110006",
     "https://karimhotels.com/contact-us/", ""),

    # ---- Rajouri Garden
    ("Rajouri Garden", "salon", "Looks Salon, Rajouri Garden",
     "F-144, Main Market, Rajouri Garden, New Delhi 110027",
     "https://www.lookssalon.in/locate-salon/new-delhi/west-delhi", ""),

    # ---- Rajendra Nagar
    ("Rajendra Nagar", "salon", "Enrich Beauty Salon",
     "27/1 Old Rajendra Nagar, New Delhi 110060",
     "https://hair-salon-en.lorealprofessionnel.com/166036-enrich-beauty-salon", ""),

    # ---- Dwarka
    ("Dwarka Sector 10", "corporate-office", "National Highways Authority of India (NHAI)",
     "G-5 & 6, Sector 10, Dwarka, New Delhi 110075",
     "https://tis.nhai.gov.in/contact.aspx", ""),
    ("Dwarka Sector 13", "spa", "O2 Spa, Radisson Blu",
     "Soul City Mall, Radisson Blu, Plot 4, Sector 13 Dwarka, New Delhi 110078",
     "https://www.nearbuy.com/delhi-ncr/o2-spa-sector-13-dwarka", ""),
    ("Dwarka Sector 14", "retail-and-mall", "Vegas Mall",
     "Plot 6, Sector 14 (North), Dwarka, New Delhi 110078",
     "https://vegasmall.in/home/contact_us", ""),

    # ---- Rithala
    ("Rithala", "retail-and-mall", "Metro Walk",
     "GA-24, Rammurti Passi Marg, Swarn Jayanti Park, Sector 10 Rohini, New Delhi 110085",
     "https://metrowalk.co.in/about/", ""),

    # ---- Karkarduma
    ("Karkarduma", "retail-and-mall", "Cross River Mall",
     "Plot 9B & 9C, CBD Ground, Vishwas Nagar, Shahdara, Delhi 110032",
     "https://www.mappls.com/a8as76", ""),

    # ---- South Extension
    ("South Extension", "retail-and-mall", "Ansal Plaza",
     "Hudco Place, Khelgaon Marg, Andrews Ganj, New Delhi 110049",
     "https://maps.apple.com/place?place-id=I7D29316BA6B8F18", ""),

    # ---- Delhi Gate
    ("Delhi Gate", "hospital-and-diagnostics", "Lok Nayak Hospital",
     "Jawaharlal Nehru Marg, Maulana Azad Medical College Campus, Delhi Gate, New Delhi 110002",
     "https://lnjp.delhi.gov.in/", ""),

    # ---- Dilshad Garden
    ("Dilshad Garden", "hospital-and-diagnostics", "Guru Teg Bahadur Hospital",
     "Tahirpur Road, GTB Enclave, Dilshad Garden, Delhi 110095",
     "https://dmshahdara.delhi.gov.in/public-utility/jag-pravesh-chandra-hospital/", ""),

    # ---- Jasola Vihar Shaheen Bagh
    ("Jasola Vihar Shaheen Bagh", "hospital-and-diagnostics", "Indraprastha Apollo Hospitals",
     "Mathura Road, Jasola Vihar, New Delhi 110076",
     "https://www.apollohospitals.com/region/delhi/contact-us/", ""),

    # ---- Karol Bagh
    ("Karol Bagh", "hospital-and-diagnostics", "Sir Ganga Ram Hospital",
     "Sir Ganga Ram Hospital Marg, Rajinder Nagar, New Delhi 110060",
     "https://sgrh.com/en/contact-us", ""),
    ("Karol Bagh", "hospital-and-diagnostics", "BLK-Max Super Speciality Hospital",
     "Pusa Road, Rajinder Nagar, New Delhi 110005",
     "https://www.maxhealthcare.in/hospital-network/blk-max-super-speciality-hospital-delhi", ""),

    # ---- Delhi Aerocity
    ("Delhi Aerocity", "sales-and-call-centres", "Accenture",
     "Worldmark 3, 5th Floor, Aerocity Hospitality District, New Delhi 110037",
     "https://www.accenture.com/en/about/location", ""),
    ("Delhi Aerocity", "hotel", "Pullman New Delhi Aerocity",
     "Asset No 2, GMR Hospitality District, IGI Airport, New Delhi 110037",
     "https://all.accor.com/hotel/7559/index.en.shtml", ""),
    ("Delhi Aerocity", "hotel", "Andaz Delhi",
     "Asset No 1, Aerocity, New Delhi 110037",
     "https://www.hyatt.com/andaz/en-US/delaz-andaz-delhi", ""),

    # ---- ITO
    ("ITO", "media-and-broadcast", "The Times of India (Times House)",
     "7 Times House, Bahadur Shah Zafar Marg, New Delhi 110002",
     "https://timesofindia.indiatimes.com/dontgetscammed/share-your-scam-story/termsandcondition/122575016.cms",
     "Address as given in the paper's own corporate office line."),

    # ---- Nehru Place
    ("Nehru Place", "corporate-office", "HCL Infosystems",
     "806 Siddharth, 96 Nehru Place, New Delhi 110019",
     "https://www.moneycontrol.com/company-facts/hclinfosystems/locations/HCL", ""),

    # ---- Tagore Garden
    ("Tagore Garden", "retail-and-mall", "Pacific Mall Tagore Garden",
     "Najafgarh Road, Tagore Garden, New Delhi 110018",
     "https://www.pacificmalls.in/tagore-garden/contact", ""),

    # ---- Shalimar Bagh
    ("Shalimar Bagh", "hospital-and-diagnostics", "Fortis Hospital, Shalimar Bagh",
     "AA-299, Shaheed Udham Singh Marg, AA Block, Shalimar Bagh, Delhi 110088",
     "https://www.practo.com/delhi/hospital/fortis-hospital-5-shalimar-bagh", ""),

    # ---- Madhuban Chowk
    ("Madhuban Chowk", "hospital-and-diagnostics", "Saroj Super Speciality Hospital",
     "Madhuban Chowk, Rohini Sector 14, New Delhi 110085",
     "https://www.sarojhospital.com/contact-us", ""),

    # ---- Punjabi Bagh West
    ("Punjabi Bagh West", "hospital-and-diagnostics", "Maharaja Agrasen Hospital",
     "West Punjabi Bagh, New Delhi 110026",
     "https://www.mahdelhi.org/en/contact", ""),

    # ---- IP Extension
    ("IP Extension", "hospital-and-diagnostics", "Max Super Speciality Hospital, Patparganj",
     "108A, I.P. Extension, Patparganj, Delhi 110092",
     "https://www.maxhealthcare.in/hospital-network/max-super-speciality-hospital-patparganj", ""),
    # ---- Khan Market
    ("Khan Market", "bakery", "L'Opera",
     "5B, Rabindra Nagar, Khan Market, New Delhi 110003",
     "https://loperaindia.com/pages/khan-market", ""),

    # ---- Rajiv Chowk (more)
    ("Rajiv Chowk", "bakery", "Wenger's",
     "Shop No A/16, near Inner Circle Road, Rajiv Chowk, Connaught Place, New Delhi 110001",
     "https://wengers.in/contact-us/", ""),
    ("Rajiv Chowk", "restaurant-and-kitchen", "Hard Rock Cafe",
     "Atma Ram Mansion, Connaught Circus, New Delhi 110001",
     "https://jsmcorp.in/hard-rock-cafe/", ""),
    ("Rajiv Chowk", "travel-and-airline", "Thomas Cook, Connaught Place",
     "Mezzanine Floor, PVR Plaza Building, H Block, Connaught Place, New Delhi 110001",
     "https://stores.thomascook.in/?view=map", ""),

    # ---- Janpath (more)
    ("Janpath", "restaurant-and-kitchen", "Saravana Bhavan, Janpath",
     "50 Atul Grove Road, Janpath, New Delhi 110001",
     "https://www.zomato.com/ncr/saravana-bhavan-janpath-new-delhi", ""),

    # ---- Barakhambha Road (more)
    ("Barakhambha Road", "restaurant-and-kitchen", "Parikrama, The Revolving Restaurant",
     "22 Antriksh Bhawan, Kasturba Gandhi Marg, Connaught Place, New Delhi 110001",
     "https://www.zomato.com/ncr/parikrama-the-revolving-restaurant-connaught-place-new-delhi", ""),

    # ---- ITO (more)
    ("ITO", "media-and-broadcast", "Business Standard (Nehru House)",
     "Nehru House, 4 Bahadur Shah Zafar Marg, New Delhi 110002",
     "https://www.business-standard.com/contact-us", ""),
    ("ITO", "media-and-broadcast", "The Indian Express (Express Building)",
     "Express Building, 9 & 10 Bahadur Shah Zafar Marg, New Delhi 110002",
     "https://www.expresshealthcare.in/archive/contacts/4/", ""),

    # ---- Nehru Place (more)
    ("Nehru Place", "hotel", "Eros Hotel New Delhi, Nehru Place",
     "Nehru Place, New Delhi 110019",
     "https://www.ihg.com/spnd/hotels/us/en/new-delhi/delen/hoteldetail/directions", ""),

    # ---- Harkesh Nagar Okhla
    ("Harkesh Nagar Okhla", "hotel", "Crowne Plaza New Delhi Okhla",
     "Plot 1, Community Centre, Okhla Phase 1, New Delhi 110020",
     "https://www.ihg.com/crowneplaza/hotels/us/en/new-delhi/ndeol/hoteldetail", ""),

    # ---- Jamia Millia Islamia (more)
    ("Jamia Millia Islamia", "hotel", "The Suryaa New Delhi",
     "MMA Road, New Friends Colony, New Delhi 110025",
     "https://www.thesuryaa.com/contact-us.html", ""),

    # ---- Paschim Vihar East
    ("Paschim Vihar East", "hotel", "Radisson Blu Hotel, New Delhi Paschim Vihar",
     "Outer Ring Road, Paschim Vihar, New Delhi 110063",
     "https://www.radissonhotels.com/en-us/hotels/radisson-blu-new-delhi-paschim-vihar", ""),

    # ---- Adarsh Nagar
    ("Adarsh Nagar", "spa", "Tattva Wellness Spa, City Park Hotel",
     "City Park Hotel, Pitampura, New Delhi 110034",
     "https://tattvaspa.com/locations/day-spa-in-delhi/tattva-wellness-spa-adarsh-nagar-pitampura-delhi/", ""),

    # ---- Delhi Aerocity (more)
    ("Delhi Aerocity", "hotel", "Lemon Tree Premier, Delhi Airport",
     "Asset No 6, Aerocity Hospitality District, IGI Airport, New Delhi 110037",
     "https://www.lemontreehotels.com/lemon-tree-premier/delhi/hotels-near-delhi-airport/contact-us", ""),

    # ---- New Delhi
    ("New Delhi", "hotel", "Ginger Rail Yatri Niwas, New Delhi station",
     "Bhav Bhuti Marg, New Delhi Railway Station, Ajmeri Gate side, New Delhi 110002",
     "https://www.mapsofindia.com/whitepages/businesses/index/gingerho",
     "An IRCTC property inside the station complex. Directory listing."),

    # ---- Lajpat Nagar (more)
    ("Lajpat Nagar", "salon", "Enrich Salon, Lajpat Nagar",
     "G-24, first floor, opposite Karnataka Bank, Lajpat Nagar, New Delhi 110024",
     "https://www.bharatibiz.com/en/enrich_69U-088009-98738",
     "Directory listing. Its current map listing gives Shop E-182, Banphul Marg, Krishna Market, Lajpat Nagar I; the address here is the one the directory publishes."),
    # ---- Sales and call centres
    ("Barakhambha Road", "sales-and-call-centres", "SBI Life Insurance, Amba Deep Building",
     "901-911, 9th Floor, Amba Deep Building, 14 Kasturba Gandhi Marg, New Delhi 110001",
     "https://branches.sbilife.co.in/location/delhi", ""),
    ("Barakhambha Road", "sales-and-call-centres", "SBI Life Insurance, Statesman House",
     "2nd Floor, B-201A to B-201G, The Statesman House, Barakhamba Road, New Delhi 110001",
     "https://branches.sbilife.co.in/location/delhi", "The insurer's own locator places it at Barakhamba Road metro."),
    ("Delhi Gate", "sales-and-call-centres", "SBI Life Insurance, Asaf Ali Road",
     "1st Floor, 4/10 and 4/11 Asaf Ali Road, New Delhi 110002",
     "https://branches.sbilife.co.in/location/delhi", ""),
    ("Pul Bangash", "sales-and-call-centres", "SBI Life Insurance, Roshanara Road",
     "1st Floor, 3953, 3966 and 3967, Roshanara Road, Subzi Mandi, New Delhi 110007",
     "https://branches.sbilife.co.in/location/delhi", ""),
    ("Patel Nagar", "sales-and-call-centres", "SBI Life Insurance, East Patel Nagar",
     "1st Floor, 13/30 East Patel Nagar, New Delhi 110008",
     "https://branches.sbilife.co.in/location/delhi", ""),
    ("Model Town", "sales-and-call-centres", "SBI Life Insurance, Model Town",
     "2nd Floor, G-3, Phase III, Model Town, New Delhi 110009",
     "https://branches.sbilife.co.in/location/delhi", ""),
    ("Rajiv Chowk", "sales-and-call-centres", "ICICI Prudential Life Insurance, Connaught Place",
     "Plot B/39, 2nd Floor, Middle Circle, Connaught Place, New Delhi 110001",
     "https://www.sulekha.com/icici-prudential-life-insurance-co-connaught-place-delhi-contact-address",
     "Directory listing."),
    ("Moti Nagar", "sales-and-call-centres", "Bajaj Allianz Life Insurance, Moti Nagar",
     "15, 716, 721 and 742, 7th Floor, DLF Tower, Shivaji Marg, Moti Nagar, New Delhi 110015",
     "https://branch.bajajlifeinsurance.com/bajaj-life-insurance-life-insurance-moti-nagar-new-delhi-162828/Home", ""),
    ("Paschim Vihar East", "sales-and-call-centres", "Axis Max Life Insurance, Paschim Vihar",
     "1st, 2nd and 3rd Floor, A-29 Gupta Towers, Community Centre, Paschim Vihar, New Delhi 110063",
     "https://www.axismaxlife.com/branches/delhi", ""),
    # ---- thin sectors, first pass
    ("Malviya Nagar", "studio-and-production", "Swastika Films (post production)",
     "Shop 24, New Market, Malviya Nagar, New Delhi 110017",
     "https://swastikafilms.com/post-production-studio-delhi-ncr/", ""),
    ("IIT Delhi", "bakery", "Theobroma, SDA Community Centre",
     "Shop No 2, Ground Floor, C-11, Safdarjung Development Area Community Centre, New Delhi 110016",
     "https://theobroma.in/store-locator/new-delhi/sda-outlet-new-delhi", ""),
    ("Punjabi Bagh", "bakery", "Elan Bake Houz",
     "26, Transport Centre, Punjabi Bagh, New Delhi 110026",
     "https://www.zomato.com/ncr/elan-bake-houz-punjabi-bagh-new-delhi", ""),
    ("Rajouri Garden", "spa", "The Leisure Spa, Rajouri Garden",
     "GN-3, Second Floor, Shivaji Enclave, Rajouri Garden, Delhi 110027",
     "https://theleisurespa.in/spa-in-delhi/", ""),
    # ---- tattoo, second outlet
    ("Dwarka Sector 14", "tattoo-studio", "Devil'z Tattooz, Vegas Mall",
     "Shop 168, 1st Floor, Block B, High Street, Vegas Mall, Dwarka, New Delhi 110075",
     "https://www.tattoosnewdelhi.com/contact-us/", ""),
    # ---- education, North Campus and Sheikh Sarai
    ("Vishwa Vidyalaya", "education-and-training", "Miranda House",
     "University of Delhi, Delhi 110007",
     "https://www.mirandahouse.ac.in/contact.php", ""),
    ("Vishwa Vidyalaya", "education-and-training", "Ramjas College",
     "University Enclave, Delhi 110007",
     "https://sites.google.com/view/ramjascollege-du/home", ""),
    ("Vishwa Vidyalaya", "education-and-training", "Hindu College",
     "Sudhir Bose Marg, University Enclave, Delhi 110007",
     "https://www.collegeadmission.in/college/hindu-college-delhi-537/contact", "Directory listing."),
    ("GTB Nagar", "education-and-training", "Kirori Mal College",
     "University of Delhi, Delhi 110007",
     "https://www.kmc.du.ac.in/home/subhomepage/1/130/126/All/All/202", ""),
    ("Panchsheel Park", "education-and-training", "College of Vocational Studies",
     "Triveni, Sheikh Sarai-II, New Delhi 110017",
     "https://cvs.du.ac.in/contact_us.php", ""),
    # ---- call centres with their own published address
    ("Harkesh Nagar Okhla", "sales-and-call-centres", "HeadwayBPO",
     "D-15, 3rd Floor, Okhla Phase 1, New Delhi 110020",
     "https://www.headwaybpo.com/contact-us/", ""),
    ("Janakpuri West", "sales-and-call-centres", "Times BPO",
     "214 No. 1, DDA Building, Janakpuri, New Delhi 110058",
     "https://www.timesbpo.com/contact/", ""),
    ("Bhikaji Cama Place", "sales-and-call-centres", "IGI Marketcare",
     "A/606, Ansal Chambers 1, Bhikaji Cama Place, New Delhi 110066",
     "https://igimarketcare.com/contact", ""),
    # ---- theatre and media, more of the city
    ("Shivaji Stadium", "theatre", "Akshara Theatre",
     "11-B, Baba Kharak Singh Marg, next to RML Hospital Emergency Gate 5, New Delhi 110001",
     "https://www.aksharatheatre.in/contact", ""),
    ("Jawaharlal Nehru Stadium", "theatre", "Lok Kala Manch",
     "20, Institutional Area, Lodi Road, New Delhi 110003",
     "https://delhitourism.gov.in/entertainment/theaters_and_auditorium.html", ""),
    ("ITO", "media-and-broadcast", "The Pioneer (Pratap Bhawan)",
     "201-205, 2nd Floor, Pratap Bhawan 5, Bahadur Shah Zafar Marg, New Delhi 110002",
     "https://dailypioneer.com/contact-us", ""),
    ("Kailash Colony", "media-and-broadcast", "NDTV (registered office)",
     "W-17, 2nd Floor, Greater Kailash I, New Delhi 110048",
     "https://www.ndtv.com/convergence/ndtv/new/feedback.aspx", "Registered office as the broadcaster publishes it."),
    ("Hauz Khas", "studio-and-production", "Voiceline Studio",
     "146-B/4, First Floor, Shahpur Jat, New Delhi",
     "https://www.voiceline.in/contact", ""),
    # ---- travel agencies
    ("Rajiv Chowk", "travel-and-airline", "SOTC, Connaught Place",
     "No B/33, First Floor, Kuthiala Building, Connaught Place, New Delhi 110001",
     "https://stores.sotc.in/locator/travel-agency-in-new-delhi/travel-agency-in-connaught-place/sotc-for-holidays-in-connaught-place-new-delhi--4fE4He/home", ""),
    ("Ghitorni", "travel-and-airline", "Cox & Kings (head office)",
     "35, 100 Feet Road, Ghitorni, New Delhi 110030",
     "https://coxandkings.com/faq", "The sales and marketing head office as the company gives it."),
    # ---- hotels, more of the city
    ("Seva Teerth", "hotel", "Taj Mahal, New Delhi",
     "Number One Mansingh Road, New Delhi 110011",
     "https://www.tajhotels.com/en-in/hotels/taj-mahal-new-delhi",
     "Station is the one DMRC now calls Seva Teerth (formerly Udyog Bhawan)."),
    ("Khan Market", "hotel", "The Oberoi, New Delhi",
     "Dr Zakir Hussain Marg, New Delhi 110003",
     "https://www.oberoihotels.com/hotels-in-delhi/contact-us/", ""),
    ("Jawaharlal Nehru Stadium", "hotel", "The Lodhi",
     "Lodhi Road, New Delhi 110003",
     "https://www.thelodhi.com/contact-us/", ""),
    ("Bhikaji Cama Place", "hotel", "Hyatt Regency Delhi",
     "Bhikaiji Cama Place, Ring Road, New Delhi 110066",
     "https://www.hyatt.com/hyatt-regency/en-US/delrd-hyatt-regency-delhi", ""),
    ("Saket", "hotel", "Sheraton New Delhi",
     "District Centre, Saket, New Delhi 110017",
     "https://www.itchotels.com/in/en/sheraton-new-delhi", ""),
    ("Delhi Aerocity", "hotel", "Novotel New Delhi Aerocity",
     "Asset No 2, Aerocity Hospitality District, IGI Airport, New Delhi 110037",
     "https://all.accor.com/hotel/7560/index.en.shtml", ""),

    # ---- tattoo studios, addresses from each studio's own site
    ("Lajpat Nagar", "tattoo-studio", "Tribal Ink Tattoos",
     "A-13, Basement, Block A, Lajpat Nagar II, New Delhi 110024",
     "https://www.tribalinktattoos.com/best-tattoo-studio-delhi", ""),
    ("Vinobapuri", "tattoo-studio", "Tattoo Villa",
     "K-100B, 2nd Floor, Central Market, Lajpat Nagar II, New Delhi 110024",
     "https://tattooartistindelhi.com/contact-us/",
     "Address as the studio publishes it. Its current map listing gives 2nd Floor, K100, opposite Domino's Pizza, Central Market."),

    # ---- spas, addresses from each spa's own site
    ("Karol Bagh", "spa", "Illume Luxury Spa",
     "15-A/57, Ground Floor, W.E.A., Karol Bagh, New Delhi 110005",
     "https://illumeluxuryspa.com/contact-us/", ""),
    ("Karol Bagh", "spa", "Fabio Spa",
     "1st Floor, 15A/61, Ajmal Khan Road, Block 15A, W.E.A., Karol Bagh, New Delhi 110005",
     "https://fabiospa.com/contact-us/", ""),

    # ---- bakeries, outlet addresses from the chain's own store locator
    ("Rajiv Chowk", "bakery", "Theobroma, Connaught Place",
     "D-28, Ground Floor, Inner Circle, Connaught Place, New Delhi 110001",
     "https://theobroma.in/store-locator/new-delhi/connaught-place-new-delhi", ""),
    ("Vinobapuri", "bakery", "Theobroma, Lajpat Nagar",
     "K-98, Ground Floor, Lajpat Nagar II, New Delhi 110024",
     "https://theobroma.in/store-locator/new-delhi/theobroma-lajpat-nagar-new-delhi", ""),

    # ---- studios and production, addresses from each studio's own contact page
    ("Okhla NSIC", "studio-and-production", "Citrus Studio",
     "E-48/3, 2nd Floor, Okhla Industrial Estate Phase 2, New Delhi 110020",
     "https://citrusstudio.in/contact", ""),
    ("Okhla NSIC", "studio-and-production", "Culture Karkhana",
     "D-9/2, Pocket D, Okhla Phase I, Okhla Industrial Estate, New Delhi 110020",
     "https://culturekarkhana.com/contact/", ""),
    ("Jasola Apollo", "studio-and-production", "Ellora Creations",
     "F-23/1, Okhla Industrial Area Phase II, New Delhi 110020",
     "https://www.elloracreations.com/contactus.html", ""),

    # ---- sales and call centres, address from the company's own locations page
    ("Barakhambha Road", "sales-and-call-centres", "Genpact",
     "12A, Ground Floor, Prakash Deep Building 7, Tolstoy Marg, New Delhi 110001",
     "https://www.genpact.com/about-us/locations", ""),

    # ---- colleges outside North Campus, addresses from each college's own site
    ("Kailash Colony", "education-and-training", "Lady Shri Ram College for Women",
     "Lajpat Nagar IV, New Delhi 110024",
     "https://lsr.edu.in/contact/", ""),
    ("Panchsheel Park", "education-and-training", "Kamala Nehru College",
     "August Kranti Marg, New Delhi 110049",
     "https://knc.du.ac.in/", ""),
    ("Panchsheel Park", "education-and-training", "Gargi College",
     "Siri Fort Road, New Delhi 110049",
     "https://www.gargicollege.in/", ""),
    ("Durgabai Deshmukh South Campus", "education-and-training", "Sri Venkateswara College",
     "Benito Juarez Road, Dhaula Kuan, New Delhi 110021",
     "https://www.svc.ac.in/SVC_MAIN/AboutUs/AboutUs.php", ""),
    ("Kalkaji Mandir", "education-and-training", "Deshbandhu College",
     "Kalkaji Main Road, Block H, Kalkaji, New Delhi 110019",
     "https://deshbandhucollege.ac.in/", ""),

    # ---- restaurants, address from the Zomato listing where the restaurant's
    # own site publishes none (main's rule for this sector only)
    ("Jama Masjid", "restaurant-and-kitchen", "Karim's, Jama Masjid",
     "16, Gali Kababian, Jama Masjid, New Delhi",
     "https://www.zomato.com/ncr/karims-jama-masjid-jama-masjid-new-delhi",
     "Address from the Zomato listing; the restaurant's own site publishes no address."),
    ("Khan Market", "restaurant-and-kitchen", "Gulati",
     "6, Pandara Road Market, New Delhi",
     "https://www.zomato.com/ncr/gulati-pandara-road-new-delhi",
     "Address from the Zomato listing; the restaurant's own site publishes no address."),
    ("Rajiv Chowk", "restaurant-and-kitchen", "Kake Da Hotel",
     "67, Municipal Market, Connaught Circle, Connaught Place, New Delhi",
     "https://www.zomato.com/ncr/kake-da-hotel-connaught-place-new-delhi",
     "Address from the Zomato listing; the restaurant's own site publishes no address."),
    ("Rajiv Chowk", "restaurant-and-kitchen", "Saravana Bhavan, Connaught Place",
     "P-13, Connaught Circle, Connaught Place, New Delhi",
     "https://www.zomato.com/ncr/saravana-bhavan-connaught-place-new-delhi",
     "Address from the Zomato listing; the restaurant's own site publishes no address."),
    ("Bhikaji Cama Place", "restaurant-and-kitchen", "Rajinder Da Dhaba",
     "AB 14, Safdarjung Enclave Market, Safdarjung, New Delhi",
     "https://www.zomato.com/ncr/rajinder-da-dhaba-safdarjung-new-delhi",
     "Address from the Zomato listing; the restaurant's own site publishes no address."),

    # ---- airlines, Delhi registered and corporate offices, from each airline's own page
    ("Janpath", "travel-and-airline", "IndiGo (InterGlobe Aviation)",
     "Upper Ground Floor, Thapar House, Gate No. 2, Western Wing, 124 Janpath, New Delhi 110001",
     "https://www.goindigo.in/contact-us.html",
     "Registered office, not a crew base or a workplace floor."),
    ("Bhikaji Cama Place", "travel-and-airline", "Sky One Airways",
     "604, Bhikaji Cama Bhawan, Bhikaji Cama Place, New Delhi 110066",
     "https://skyoneairways.in/contact",
     "Charter operator's Delhi corporate office."),

    # ---- tattoo studios with a full address on their own site
    ("Hauz Khas", "tattoo-studio", "Sea of Ink Tattoos, Hauz Khas",
     "Building Number 12, First Floor, Hauz Khas Village, New Delhi 110016",
     "https://seaofinktattoos.com/contact-us", ""),
    # ---- bakeries, more outlets from the chain's own store locator
    ("Rajouri Garden", "bakery", "Theobroma, Rajouri Garden",
     "J-13/56, Ground Floor, Rajouri Garden, New Delhi 110027",
     "https://theobroma.in/store-locator/new-delhi/theobroma-rajouri-garden-new-delhi", ""),
    ("Janakpuri East", "bakery", "Theobroma, Vikas Puri",
     "MID Flat No-91, Ground Floor, Block/Pocket KG-1, Housing Estate, Vikas Puri, New Delhi 110018",
     "https://theobroma.in/store-locator/new-delhi/theobroma-vikas-puri-new-delhi", ""),

    ("Khan Market", "bakery", "L'Opera, Bikaner House",
     "Bikaner House Complex, Pandara Road, India Gate, New Delhi 110003",
     "https://loperaindia.com/pages/bikaner-house", ""),
    ("Greater Kailash", "bakery", "L'Opera, Greater Kailash II",
     "M-37, M Block Market, Greater Kailash II, New Delhi 110048",
     "https://loperaindia.com/pages/greater-kailash-2", ""),

    # ---- retail, store addresses from the chain's own store pages
    ("Tagore Garden", "retail-and-mall", "Decathlon, Pacific Mall Tagore Garden",
     "LGF-27, Pacific Mall, Najafgarh Road, opposite Woodland Park, Tagore Garden, New Delhi 110018",
     "https://www.decathlon.in/store/tagoregarden", ""),
    ("Rithala", "retail-and-mall", "Decathlon, Rohini",
     "1st Floor, Metro Walk Mall, near Rithala Metro Station, Sector 10, Rohini, New Delhi 110085",
     "https://www.decathlon.in/store/rohini", ""),
    ("Saket", "retail-and-mall", "Decathlon, Select Citywalk Saket",
     "LGF-09-A, Nexus Select Citywalk Mall, District Centre, Sector 6, Pushp Vihar, New Delhi 110017",
     "https://www.decathlon.in/store/saket", ""),
    ("Karol Bagh", "retail-and-mall", "Westside, Pusa Road",
     "Plot No 30, Pusa Road, Karol Bagh, near Metro Pillar 110, New Delhi 110005",
     "https://www.westside.com/apps/s/storelocator/delhi/delhi/delhi-pusa-road-w350", ""),
    ("Dr. Baba Saheb Ambedkar Hospital", "retail-and-mall", "Westside, Unity One Mall Rohini",
     "Unity One Mall, Rohini West, New Delhi 110085",
     "https://www.westside.com/apps/s/storelocator/delhi/newdelhi/unity-one-mall-rohini-w104", ""),
    ("South Extension", "retail-and-mall", "Westside, South Extension",
     "Plot No 5, Block M-2, next to HP petrol pump, South Extension I, New Delhi 110049",
     "https://www.westside.com/apps/s/storelocator/delhi/newdelhi/south-extn-w088", ""),
    ("Vishwa Vidyalaya", "retail-and-mall", "Westside, Kamala Nagar",
     "U005, 115-A Kamala Nagar, Bichcha Mal Building, near Pachranga Achar, Delhi 110007",
     "https://www.westside.com/apps/s/storelocator/delhi/delhi/bichcha-mal-building-kamala-nagar", ""),
    ("Tagore Garden", "retail-and-mall", "Lifestyle, Pacific Mall Tagore Garden",
     "Pacific Mall, Tagore Garden, New Delhi 110018",
     "https://stores.lifestylestores.com/lifestyle-stores-pacific-mall-shopping-centre-tagore-garden-new-delhi-68804/Home", ""),

    ("Punjabi Bagh West", "tattoo-studio", "Sea of Ink Tattoos, Punjabi Bagh",
     "23, N W Avenue Road, Club Road, West Punjabi Bagh, New Delhi 110026",
     "https://seaofinktattoos.com/contact-us", ""),

    # ---- salons, outlet addresses from the chain's own locator or salon page
    ("Barakhambha Road", "salon", "Geetanjali Salon, Scindia House",
     "No 7, Scindia House, Block N, New Delhi 110001",
     "https://salons.geetanjalisalon.com/", ""),
    ("Khan Market", "salon", "Geetanjali Salon, Khan Market",
     "Shop No 41, Rabindra Nagar, New Delhi 110003",
     "https://salons.geetanjalisalon.com/", ""),
    ("Khan Market", "salon", "TONI&GUY, Khan Market",
     "1st and 2nd Floor, Shop No 44, Khan Market, Rabindra Nagar, New Delhi 110003",
     "https://toniandguy.com/pages/khan-market", ""),

    # ---- spa, address from the spa's own contact page
    ("Karol Bagh", "spa", "Treat International Spa",
     "17A/61, Block 8, W.E.A., Karol Bagh, New Delhi 110005",
     "https://treatinternationalspa.com/contact-us", ""),
    ("Hauz Khas", "spa", "Rainbow Spa",
     "C7, SDA Market, Hauz Khas, Green Park, New Delhi 110016",
     "https://rainbowspa.in/", ""),
    ("Hauz Khas", "spa", "Euphoria Wellness Spa",
     "1st Floor, C8, SDA Market, above Subway, behind PNB Bank, Hauz Khas Enclave, New Delhi 110016",
     "https://euphoriawellnessspa.in/", ""),
    ("Hauz Khas", "spa", "Greek Spa",
     "First Floor, E-48, Hauz Khas Market, New Delhi 110016",
     "https://greekspa.co.in/contact/", ""),
    ("Green Park", "spa", "Aluna Luxury Spa",
     "2nd Floor, Main Green Park Market, 37/A, Block S, New Delhi 110016",
     "https://alunaluxuryspa.com/contact.php", ""),

    # ---- tattoo studio with a full address on its own site
    ("Karol Bagh", "tattoo-studio", "New Delhi Tattoo",
     "16A/2, W.E.A., Karol Bagh, New Delhi 110060",
     "https://www.newdelhitattoo.com/", ""),
    # ---- Studios and production: each address read off the studio's own site.
    ("Jasola Apollo", "studio-and-production", "Maestro Film and Music Studios",
     "B25, First Floor, Pocket B, Okhla Phase I, Okhla Industrial Estate, Delhi 110020",
     "https://maestrofilmandmusicstudios.in/about-us/", ""),
    ("Harkesh Nagar Okhla", "studio-and-production", "Manndakini Universal Studios",
     "A/127, First Floor, Okhla Phase II, New Delhi 110020",
     "https://manndakiniuniversalstudio.in/",
     "The map listing gives the same building as A-127, DDA Shed, Block A, Okhla Phase II."),
    ("Harkesh Nagar Okhla", "studio-and-production", "SW Studios",
     "E-40/7, Second Floor, Okhla Phase 2, New Delhi 110020",
     "https://swstudios.in/",
     "The map listing gives the same building as E-40/7, Pocket D, Okhla Phase II."),
    ("Malviya Nagar", "studio-and-production", "Studio309",
     "A-11, Geetanjali Marg, Shivalik, New Delhi 110017",
     "https://studio309.in/contact_us.html",
     "An ad film house with offices in Delhi, Mumbai and Bangalore. The walk time is measured to the address point for A-11 Geetanjali Marg; the studio itself has no place listing on the map."),
    ("Okhla NSIC", "studio-and-production", "Pixel Film Production",
     "211, Okhla Industrial Estate, Phase III, New Delhi 110020",
     "https://www.pixelfilmproduction.com/contacts",
     "The walk time is measured to the address point for 211, Okhla Industrial Estate Phase 3 Road; the company itself has no place listing on the map. Its own site also lists a studio at 40/10, Basement, C R Park, which is not this row."),
    ("Sarita Vihar", "studio-and-production", "Studiomaker",
     "F-32, Okhla Industrial Area, Phase-I, New Delhi 110020",
     "https://studiomaker.in/contact/", ""),
    # ---- Travel: branch addresses published by the operator.
    ("Karol Bagh", "travel-and-airline", "Akbar Travels of India",
     "Plot No 17, 1st Floor, Opp City Hospital, Pusa Road, Karol Bagh, New Delhi 110005",
     "https://www.akbartravels.com/address/akbar-travels-delhi", ""),
    ("Barakhamba Road", "travel-and-airline", "Riya Travel (New Delhi branch)",
     "119, New Delhi House, 27 Barakhamba Road, Connaught Place, New Delhi 110001",
     "https://riyagroup.travel/contact-us",
     "The map listing gives the same building as 1st Floor, 27, Barakhamba Road."),
    # ---- Lakme Salon: branches listed on the brand's own Delhi salon locator.
    ("Nehru Enclave", "salon", "Lakme Salon, Chittaranjan Park",
     "No B/315, Upper Ground Floor, Block B, Chittaranjan Park, New Delhi 110019",
     "https://salons.lakmesalon.in/location/delhi", ""),
    ("Dwarka Sector 9", "salon", "Lakme Salon, Ramphal Chowk Sector 7 Dwarka",
     "D-415, 1st Floor, Ramphal Chowk Road, Sector 7, Dwarka, New Delhi 110045",
     "https://salons.lakmesalon.in/location/delhi",
     "The map listing gives the same building as First Floor, D-415, Ramphal Chowk Rd, Block D, Palam Extension, Sector 7 Dwarka, and puts it in PIN 110077 rather than the locator's 110045."),
    ("Greater Kailash", "salon", "Lakme Salon, Greater Kailash II",
     "No M/61, Ground Floor, M Block Market, Greater Kailash II, New Delhi 110048",
     "https://salons.lakmesalon.in/location/delhi", ""),
    ("South Extension", "salon", "Lakme Salon, South Extension II",
     "No E/32, 2nd Floor, Part 2, South Extension, New Delhi 110049",
     "https://salons.lakmesalon.in/location/delhi", "Above McDonald's."),
    ("Vasant Vihar", "salon", "Lakme Salon, Vasant Vihar",
     "No 13, Community Centre, Basant Lok, Vasant Vihar, New Delhi 110057",
     "https://salons.lakmesalon.in/location/delhi", ""),
    ("Dabri Mor - Janakpuri South", "salon", "Lakme Salon, Janakpuri",
     "No 240, Block C2A, Lal Sai Mandir Marg, Janakpuri, New Delhi 110058",
     "https://salons.lakmesalon.in/location/delhi", ""),
    # ---- Performing arts venues and news organisations, addresses from their own sites.
    ("Khan Market", "theatre", "India International Centre",
     "40, Max Mueller Marg, Lodhi Estate, New Delhi 110003",
     "https://iicdelhi.in/contact-us",
     "A cultural centre with auditoria that programme music, dance and theatre, so it hires stage, light, sound and front-of-house staff."),
    ("Jor Bagh", "theatre", "Alliance Francaise de Delhi",
     "72, KK Birla Lane, Lodhi Estate, New Delhi 110003",
     "https://afdelhi.org/locations/alliance-francaise-de-delhi/",
     "Runs the M L Bhartia Auditorium and a cultural programme alongside its language school."),
    ("Durgabai Deshmukh South Campus", "theatre", "Kathak Kendra",
     "2, San Martin Marg, Chanakyapuri, New Delhi 110021",
     "https://kathakkendra.in/contact-us/",
     "The Kathak teaching and performance institution of the Sangeet Natak Akademi."),
    ("Mandi House", "theatre", "Sangeet Natak Akademi (Rabindra Bhavan)",
     "Rabindra Bhavan, 35 Ferozeshah Road, New Delhi 110001",
     "https://www.sangeetnatak.gov.in/",
     "The national academy for performing arts; its registered office is Rabindra Bhavan, and the building also holds its galleries and auditoria."),
    ("Patel Chowk", "media-and-broadcast", "Press Trust of India (PTI Building)",
     "PTI Building, 4 Parliament Street, New Delhi 110001",
     "https://www.ptinews.com/public-notice", ""),
    ("Barakhamba Road", "media-and-broadcast", "Amar Ujala",
     "1101, 11th Floor, Antriksh Bhawan, 22 Kasturba Gandhi Marg, New Delhi 110001",
     "https://www.amarujala.com/company-information",
     "The registered office, read off the paper's own company page. Its corporate office is in Noida and is not this row. The walk time is measured to the address point for Antriksh Bhawan, which has no place listing of its own."),
    ("ITO", "media-and-broadcast", "ThePrint",
     "3rd Floor, 9 & 10 Bahadur Shah Zafar Marg, New Delhi 110002",
     "https://theprint.in/contact/",
     "The same building as the Indian Express; ThePrint occupies the 3rd floor."),
    # ---- The last three: one bakery, one restaurant, one corporate office.
    ("Dwarka Sector 12", "bakery", "Bikanervala, Sector 12 Dwarka",
     "Plot No. 10, Block A, Sector 12, Dwarka, New Delhi 110075",
     "https://bikanervala.com/pages/delhi", ""),
    ("Rajouri Garden", "restaurant-and-kitchen", "Barbeque Nation, Rajouri Garden",
     "A2/41, 3rd Floor, Block A, Rajouri Garden, New Delhi 110027",
     "https://www.barbequenation.com/restaurants/new-delhi/block-a-rajouri-garden", ""),
    ("Vasant Vihar", "corporate-office", "Maruti Suzuki India",
     "1, Nelson Mandela Road, Vasant Kunj, New Delhi 110070",
     "https://www.marutisuzuki.com/corporate/reach-us",
     "Registered office and head office, read off the company's own reach-us page."),
    # ---- Spa filled to twelve: two more Tattva outlets, each on its own page.
    ("Janakpuri West", "spa", "Tattva Wellness Spa, Hyatt Centric Janakpuri",
     "Tattva Wellness Spa, Hyatt Centric, District Centre, Janakpuri, New Delhi 110058",
     "https://tattvaspa.com/locations/day-spa-in-delhi/tattva-wellness-spa-district-centre-janakpuri-delhi/", ""),
    ("Peeragarhi", "spa", "Tattva Wellness Spa, Radisson Blu Paschim Vihar",
     "Tattva Wellness Spa, Radisson Blu Hotel, Outer Ring Road, Sunder Vihar, Paschim Vihar, New Delhi 110087",
     "https://tattvaspa.com/locations/day-spa-in-delhi/tattva-wellness-spa-outer-ring-rd-paschim-vihar-delhi/", ""),
]

SLUG_OVERRIDE = {"A.I.I.M.S.": "aiims"}

# Old station names still resolve: a link copied before the spelling was unified
# lands on the station's page today. Built from the same table search uses.
SLUG_ALIASES = {}
for _old_name, _new_name in CANONICAL.items():
    _a = SLUG_OVERRIDE.get(_old_name) or re.sub(r"[^a-z0-9]+", "-", _old_name.lower()).strip("-")
    _b = SLUG_OVERRIDE.get(_new_name) or re.sub(r"[^a-z0-9]+", "-", _new_name.lower()).strip("-")
    if _a != _b:
        SLUG_ALIASES[_a] = _b

CLUSTERS = [
    ("Nehru Place", "corporate-office", "Nehru Place office towers",
     "Nehru Place, New Delhi 110019",
     "https://www.google.com/maps/search/?api=1&query=Nehru%20Place%2C%20New%20Delhi",
     "A cluster: Delhi's densest IT and back-office quarter, twenty-odd towers. Only the tenants named on this page have a checked address; the rest of the towers are not individually verified."),
    ("Harkesh Nagar Okhla", "studio-and-production", "Okhla industrial and studio pocket",
     "Okhla Industrial Area, New Delhi 110020",
     "https://www.google.com/maps/search/?api=1&query=Okhla%20Industrial%20Area%20Phase%20I%2C%20New%20Delhi",
     "A cluster: print, packaging and production units with post-production and audio studios through Phases I to III. Tenants are not named here because none was verified one by one."),
]

def slug(s):
    s = s.lower()
    s = s.replace("&", "and")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s

PIN_ORDER = ["sales-and-call-centres", "hospital-and-diagnostics", "salon", "travel-and-airline"]

# His words for the four he named, and the plain words for the rest. Search reads
# these beside the sector's own name, so "cabin crew" finds Travel and airlines
# without a second taxonomy existing anywhere.
SYNS = {
    "sales-and-call-centres": ["sales", "bpo", "call centre", "call center", "tele sales", "telesales", "insurance", "outbound", "customer support", "customer service", "policy", "branch", "back office", "voice", "delivery floor", "process"],
    "hospital-and-diagnostics": ["nursing", "nurse", "hospital", "diagnostics", "medical", "ward"],
    "salon": ["makeup", "make up", "beauty", "salon", "hair", "barber", "grooming", "nail"],
    "travel-and-airline": ["flight attendant", "cabin crew", "air hostess", "aviation", "airline", "travel", "ticketing"],
    "hotel": ["hotel", "hospitality", "front office", "housekeeping", "banquet"],
    "spa": ["spa", "wellness", "massage", "therapy"],
    "bakery": ["bakery", "baker", "patisserie", "cake"],
    "restaurant-and-kitchen": ["restaurant", "kitchen", "chef", "cafe", "bar", "service"],
    "media-and-broadcast": ["media", "news", "broadcast", "television", "newspaper", "radio", "journalism"],
    "studio-and-production": ["studio", "production", "post production", "shoot", "audio"],
    "theatre": ["theatre", "theater", "stage", "performing arts", "drama", "auditorium"],
    "tattoo-studio": ["tattoo", "piercing", "tattoo artist"],
    "retail-and-mall": ["retail", "mall", "store", "shopping", "shop"],
    "corporate-office": ["corporate", "office", "head office", "registered office", "psu"],
    "education-and-training": ["education", "college", "university", "institute", "school", "training"],
}

# The one row that is the role itself rather than a place that employs it: the
# airline is where cabin crew are based. Every other sector's rows are the
# employers of that trade, so there is nothing to lead with and nothing invented.
LEAD = {"Air India (Airlines House)"}


def haversine(a1, o1, a2, o2):
    r = 6371.0
    p1, p2 = math.radians(a1), math.radians(a2)
    dp, dl = p2 - p1, math.radians(o2 - o1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def slugify(s):
    s = s.lower().replace("&", "and")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s


def station_slug(name):
    return SLUG_OVERRIDE.get(name) or slugify(name)


def main():
    geo = {}
    try:
        with open("/tmp/geo.json") as f:
            geo = json.load(f)
    except Exception:
        pass
    # Pins read off each employer's own Google Maps place page. These are the
    # authority: a place pin is the venue itself, where a geocoder only ever
    # guesses from the address text. Same gate as the geocoder: a pin that lands
    # outside the station's own area is refused rather than trusted.
    places = {}
    try:
        with open(os.path.join(HERE, "tools", "places.json")) as f:
            places = json.load(f)
    except Exception:
        pass
    net = {x["name"]: x for x in json.load(open(os.path.join(HERE, "stations.json")))}

    stations = {}
    for station, sector, name, addr, src, note in ROWS + [(c[0], c[1], c[2], c[3], c[4], c[5]) for c in CLUSTERS]:
        is_cluster = any(c[2] == name and c[0] == station for c in CLUSTERS)
        station = canon(station)
        st = stations.setdefault(station, {
            "slug": station_slug(station), "name": station, "al": alias_text(station),
            "lat": net.get(station, {}).get("lat"), "lon": net.get(station, {}).get("lon"),
            "employers": []})
        row = {"id": f"{slugify(name)}--{station_slug(station)}", "n": name, "s": sector,
               "a": addr, "src": src, "st": station_slug(station), "stn": station}
        if note:
            row["note"] = note
        if is_cluster:
            row["cluster"] = True
        if name in LEAD:
            row["lead"] = True
        pl = places.get(name) or {}
        if pl.get("lat") is not None and pl.get("lon") is not None:
            stl = net.get(station) or {}
            if stl.get("lat") is not None:
                pkm = round(haversine(stl["lat"], stl["lon"], pl["lat"], pl["lon"]), 2)
                if pkm <= 2.5:
                    row["km"] = round(pkm, 1)
                    row["min"] = max(1, int(round(pkm * 1.35 / 0.075)))
                    row["fix"] = "address" if pl.get("kind") == "address-point" else "place"
                    if row["fix"] == "address" and "address point" not in row.get("note", ""):
                        tail = ("The walk time is measured to the address point for this building; "
                                "it has no place listing of its own on the map.")
                        row["note"] = (row["note"] + " " + tail).strip() if row.get("note") else tail
                    row["pt"] = [pl["lat"], pl["lon"]]
                    st["employers"].append(row)
                    continue
        g = geo.get(addr) or {}
        if g.get("ok"):
            km = round(float(g["km"]), 1)
            row["km"] = km
            row["min"] = max(1, int(round(km * 1.35 / 0.075)))
            row["fix"] = g.get("type") or "place"
        st["employers"].append(row)

    # A row with no point of its own says why, so a blank is never read as unfinished work.
    for st in stations.values():
        for row in st["employers"]:
            if row.get("min") or row.get("cluster"):
                continue
            tail = ("No walk time: this address has no point of its own on the map, "
                    "and a mall, market or street point is not the shop's door.")
            row["note"] = (row["note"] + " " + tail).strip() if row.get("note") else tail

    sec_index = {s[0]: i for i, s in enumerate(SECTORS)}
    for st in stations.values():
        st["employers"].sort(key=lambda r: (sec_index[r["s"]], 0 if r.get("lead") else 1, r["n"].lower()))

    stations_out = sorted(stations.values(), key=lambda s: s["name"].lower())
    sectors_out = []
    for slug_ in PIN_ORDER:
        sectors_out.append(next(s for s in SECTORS if s[0] == slug_))
    for s in SECTORS:
        if s[0] not in PIN_ORDER:
            sectors_out.append(s)
    sectors = []
    for i, (slug_, name, line) in enumerate(sectors_out):
        d = {"slug": slug_, "name": name, "line": line, "syn": SYNS.get(slug_, [])}
        if slug_ in PIN_ORDER:
            d["pin"] = PIN_ORDER.index(slug_) + 1
        sectors.append(d)

    # A row moved to its true nearest station still has to be findable from the
    # station he would look on first: anything within a kilometre of another
    # station is listed there too, with its distance, and links to its own row.
    by_name = {s["name"]: s for s in stations_out}
    for s in stations_out:
        s["nearby"] = []
    for s in stations_out:
        for row in s["employers"]:
            pt = row.get("pt")
            if not pt:
                continue
            for other in stations_out:
                if other is s or other.get("lat") is None:
                    continue
                d = haversine(pt[0], pt[1], other["lat"], other["lon"])
                if d <= 1.0:
                    other["nearby"].append({
                        "id": row["id"], "n": row["n"], "s": row["s"],
                        "km": round(d, 1), "stn": s["name"], "slug": s["slug"]})
    for s in stations_out:
        s["nearby"].sort(key=lambda r: r["km"])

    data = {
        "version": 2,
        "built": "2027-01-02",
        "note": ("Every row names an employer whose address was read off a page that publishes it, "
                 "and the page is recorded with the row. A tower or pocket whose tenants could not be "
                 "named one at a time is a cluster row and says so. The station is the one that serves "
                 "the address. A walk time appears only where the address itself was placed on the map "
                 "inside the station's own area; where it could not be placed, the station is shown "
                 "without a time rather than with a guess."),
        "sectors": sectors,
        "stations": stations_out,
        "slugAliases": SLUG_ALIASES,
    }

    path = os.path.join(HERE, "employers.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")

    rows = sum(len(s["employers"]) for s in stations_out)
    timed = sum(1 for s in stations_out for e in s["employers"] if e.get("min"))
    secs = {e["s"] for s in stations_out for e in s["employers"]}
    print("READ-BACK from the written file:", rows, "employers,", len(stations_out), "stations,",
          len(secs), "sectors,", timed, "with a measured walk time")
    print("sector order:", ", ".join(s["slug"] for s in sectors[:4]), "| pinned")
    print("missing sectors:", [s[0] for s in SECTORS if s[0] not in secs])


main()
