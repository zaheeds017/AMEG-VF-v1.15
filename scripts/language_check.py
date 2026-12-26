"""Small, authored smoke test. These examples are not a held-out news benchmark."""
import csv
from pathlib import Path
from app.main import api
from fastapi.testclient import TestClient

CASES={
'eng_Latn':('The capital of India is New Delhi.','Mars has rings.'),
'tel_Telu':('భారతదేశ రాజధాని న్యూఢిల్లీ.','అంగారక గ్రహానికి వలయాలు ఉన్నాయి.'),
'hin_Deva':('भारत की राजधानी नई दिल्ली है।','मंगल ग्रह के छल्ले हैं।'),
'tam_Taml':('இந்தியாவின் தலைநகரம் புது தில்லி.','செவ்வாய் கிரகத்திற்கு வளையங்கள் உள்ளன.'),
'kan_Knda':('ಭಾರತದ ರಾಜಧಾನಿ ನವದೆಹಲಿ.','ಮಂಗಳ ಗ್ರಹಕ್ಕೆ ಉಂಗುರಗಳಿವೆ.'),
'mal_Mlym':('ഇന്ത്യയുടെ തലസ്ഥാനം ന്യൂഡൽഹിയാണ്.','ചൊവ്വയ്ക്ക് വളയങ്ങളുണ്ട്.'),
'mar_Deva':('भारताची राजधानी नवी दिल्ली आहे.','मंगळ ग्रहाला कडी आहेत.'),
'ben_Beng':('ভারতের রাজধানী নয়াদিল্লি।','মঙ্গল গ্রহের বলয় আছে।'),
'urd_Arab':('بھارت کا دارالحکومت نئی دہلی ہے۔','مریخ کے گرد حلقے ہیں۔'),
'guj_Gujr':('ભારતની રાજધાની નવી દિલ્હી છે.','મંગળ ગ્રહને વલયો છે.'),
'fra_Latn':('La capitale de l’Inde est New Delhi.','Mars a des anneaux.'),
'deu_Latn':('Die Hauptstadt Indiens ist Neu-Delhi.','Mars hat Ringe.'),
'spa_Latn':('La capital de India es Nueva Delhi.','Marte tiene anillos.'),
'arb_Arab':('عاصمة الهند هي نيودلهي.','للمريخ حلقات.'),
'zho_Hans':('印度的首都是新德里。','火星有光环。'),
'jpn_Jpan':('インドの首都はニューデリーです。','火星には環があります。')
}


def run():
    with TestClient(api) as client, Path('evaluation/languages.csv').open('w',encoding='utf8',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['language','input','expected','english','observed'])
        for code,examples in CASES.items():
            for claim,label in zip(examples,['Supported','Refuted']):
                r=client.post('/api/verify',json={'text':claim,'language':code})
                r.raise_for_status()
                result=r.json()['claims']
                pred=result[0]['verdict'] if len(result)==1 else 'Uncertain'
                writer.writerow([code,claim,label,' | '.join(c['claim'] for c in result),pred])
            f.flush()
            print(code,flush=True)


if __name__=='__main__':
    run()
