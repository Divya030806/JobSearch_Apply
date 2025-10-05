from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
from webdriver_manager.chrome import ChromeDriverManager

import time
import re
from typing import List, Dict
import logging
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class HiringDetailsScraper:
    def __init__(self):
        self.setup_driver()
        self.scrape_date = datetime.now().strftime("%Y-%m-%d")  # Record the date when the scraper is run
    
    def setup_driver(self):
        """Setup Chrome driver with improved anti-detection and timeout."""
        chrome_options = Options()
    
    # Anti-detection options
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option('excludeSwitches', ['enable-automation'])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-webrtc')  # Disable WebRTC to reduce errors
    
    # Initialize driver with timeout
        self.driver = webdriver.Chrome(options=chrome_options)
        self.driver.set_page_load_timeout(120)  # Set timeout to 120 seconds
    
    # Anti-detection CDP commands
        self.driver.execute_cdp_cmd('Network.setUserAgentOverride', {
        "userAgent": 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    })
        self.driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": """
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        })
        """
    })
        self.wait = WebDriverWait(self.driver, 10)
        logger.info("Chrome driver initialized with anti-detection measures and timeout")
    

    def human_like_delay(self):
        import random
        """Add random delay to mimic human behavior"""
        time.sleep(random.uniform(2, 5))

    def scroll_page(self):
        import random
        """Scroll down the page gradually like a human"""
        total_height = self.driver.execute_script("return document.body.scrollHeight")
        for i in range(1, 10):
            self.driver.execute_script(f"window.scrollTo(0, {total_height * i / 10});")
            time.sleep(random.uniform(0.1, 0.3))
    def setup_driver_with_proxy(self, proxy=None):
        """Setup Chrome driver with proxy support"""
        chrome_options = Options()
        # Add all previous options
        
        if proxy:
            chrome_options.add_argument(f'--proxy-server={proxy}')
        
        self.driver = webdriver.Chrome(options=chrome_options)
        # Add the CDP commands as in the improved setup
    
                
    def search_companies_hiring(self, location: str, company_format: str, domain: str) -> List[Dict[str, str]]:
        """Search for companies hiring in the specified location, format, and domain across multiple platforms"""
        company_listings = []
        
        # Search Google for companies
        companies_from_google = self.search_google_for_companies(location, company_format, domain)
        company_listings.extend(companies_from_google)
        
        # Search LinkedIn for companies
        companies_from_linkedin = self.search_linkedin_for_companies(location, company_format, domain)
        company_listings.extend(companies_from_linkedin)
        
        # Search Indeed for companies
        companies_from_indeed = self.search_indeed_for_companies(location, company_format, domain)
        company_listings.extend(companies_from_indeed)
        
        # Search Glassdoor for companies
        companies_from_glassdoor = self.search_glassdoor_for_companies(location, company_format, domain)
        company_listings.extend(companies_from_glassdoor)
        
        # Remove duplicates based on company name
        unique_companies = {}
        for company in company_listings:
            if company['name'] not in unique_companies:
                unique_companies[company['name']] = company
        
        return list(unique_companies.values())
    
    def search_google_for_companies(self, location: str, company_format: str, domain: str) -> List[Dict[str, str]]:
        try:
            logger.info(f"Searching Google for {company_format} companies hiring in {location} for {domain} roles")
            search_query = f"{company_format} companies hiring {domain} in {location}"
            url = f"https://www.google.com/search?q={search_query.replace(' ', '+')}"
            self.load_page_with_retry(url)
        
            try:
                accept_button = self.wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'Accept all')]")))
                accept_button.click()
                logger.debug("Accepted Google cookies")
            except:
                logger.debug("No cookie prompt found on Google")
        
        # Wait for search results
            WebDriverWait(self.driver, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR, "div.g")))
            search_results = self.driver.find_elements(By.CSS_SELECTOR, "div.g")
        
            companies = []
            for result in search_results[:5]:
                try:
                    title_elem = result.find_element(By.CSS_SELECTOR, "h3")
                    title = title_elem.text.lower()
                # Filter out non-company titles
                    if "jobs in" in title or "vacancies" in title or "top" in title:
                        continue
                    company_name = title.split(" - ")[0] if " - " in title else title
                
                    url_elem = result.find_element(By.CSS_SELECTOR, "a")
                    url = url_elem.get_attribute("href")
                
                    try:
                        snippet_elem = result.find_element(By.CSS_SELECTOR, "div.IsZvec, div.VwiC3b")
                        snippet = snippet_elem.text
                    except:
                        snippet = "No description available"
                
                    companies.append({
                        "name": company_name.capitalize(),
                        "url": url,
                        "description": snippet,
                        "source": "Google Search",
                        "location": location,
                        "format": company_format,
                        "domain": domain,
                        "scrape_date": self.scrape_date
                    })
                except Exception as e:
                    logger.warning(f"Error extracting Google search result: {str(e)}")
        
            logger.info(f"Found {len(companies)} potential companies from Google")
            return companies
        except Exception as e:
            logger.error(f"Error during Google search for companies: {str(e)}")
            return []
    
    def search_linkedin_for_companies(self, location: str, company_format: str, domain: str) -> List[Dict[str, str]]:
        """Search LinkedIn for companies hiring in the specified location, format, and domain"""
        try:
            logger.info(f"Searching LinkedIn for {company_format} companies hiring in {location} for {domain} roles")
            self.driver.get(f"https://www.linkedin.com/jobs/search/?keywords={domain}&location={location.replace(' ', '%20')}")
            
            time.sleep(3)
            
            try:
                # Handle potential cookie popup
                cookie_button = self.driver.find_element(By.XPATH, "//button[contains(@action-type, 'ACCEPT')]")
                cookie_button.click()
                time.sleep(1)
            except:
                logger.debug("No cookie prompt found on LinkedIn")
            
            # Extract company names from job listings
            companies = []
            job_cards = self.driver.find_elements(By.CSS_SELECTOR, ".base-card.base-card--link.job-search-card")
            
            if not job_cards:  # If we can't find the newer CSS selector, try the older one
                company_elements = self.driver.find_elements(By.CSS_SELECTOR, "h4.base-search-card__subtitle")
            
                unique_companies = set()
                for company_elem in company_elements[:10]:  # Limit to first 10 companies
                    try:
                        company_name = company_elem.text.strip()
                        if company_name and company_name not in unique_companies:
                            unique_companies.add(company_name)
                            
                            # Try to get the company URL
                            try:
                                url_elem = company_elem.find_element(By.XPATH, "./a")
                                url = url_elem.get_attribute("href")
                                # Extract LinkedIn ID from URL
                                linkedin_id = url.split('/')[-1] if '/' in url else company_name.lower().replace(' ', '-')
                            except:
                                url = f"https://www.linkedin.com/company/{company_name.lower().replace(' ', '-')}"
                                linkedin_id = company_name.lower().replace(' ', '-')
                            
                            companies.append({
                                "name": company_name,
                                "url": url,
                                "description": f"{company_format} company hiring {domain} roles in {location}",
                                "source": "LinkedIn Jobs",
                                "location": location,
                                "format": company_format,
                                "domain": domain,
                                "linkedin_id": linkedin_id,
                                "scrape_date": self.scrape_date  # Add scrape date
                            })
                    except Exception as e:
                        logger.warning(f"Error extracting LinkedIn company: {str(e)}")
            else:
                # Use the newer job card format
                unique_companies = set()
                for job_card in job_cards[:10]:  # Limit to first 10 job cards
                    try:
                        # Get company name
                        company_elem = job_card.find_element(By.CSS_SELECTOR, "h4.base-search-card__subtitle")
                        company_name = company_elem.text.strip()
                        
                        if company_name and company_name not in unique_companies:
                            unique_companies.add(company_name)
                            
                            # Get company URL and LinkedIn ID
                            try:
                                url_elem = company_elem.find_element(By.XPATH, "./a")
                                url = url_elem.get_attribute("href")
                                # Extract LinkedIn ID from URL
                                linkedin_id = url.split('/')[-1] if '/' in url else company_name.lower().replace(' ', '-')
                            except:
                                url = f"https://www.linkedin.com/company/{company_name.lower().replace(' ', '-')}"
                                linkedin_id = company_name.lower().replace(' ', '-')
                            
                            # Try to get the job title
                            try:
                                title_elem = job_card.find_element(By.CSS_SELECTOR, "h3.base-search-card__title")
                                job_title = title_elem.text.strip()
                            except:
                                job_title = f"{domain} role"
                            
                            # Try to get more location info
                            try:
                                location_elem = job_card.find_element(By.CSS_SELECTOR, ".job-search-card__location")
                                detailed_location = location_elem.text.strip()
                            except:
                                detailed_location = location
                            
                            companies.append({
                                "name": company_name,
                                "url": url,
                                "description": f"{company_format} company hiring {domain} roles in {location}",
                                "source": "LinkedIn Jobs",
                                "location": detailed_location,
                                "format": company_format,
                                "domain": domain,
                                "linkedin_id": linkedin_id,
                                "job_title": job_title,
                                "scrape_date": self.scrape_date
                            })
                    except Exception as e:
                        logger.warning(f"Error extracting LinkedIn company: {str(e)}")
            
            logger.info(f"Found {len(companies)} companies from LinkedIn")
            return companies
            
        except Exception as e:
            logger.error(f"Error during LinkedIn search for companies: {str(e)}")
            return []
    
    def search_naukri_for_companies(self, location: str, company_format: str, domain: str) -> List[Dict[str, str]]:
        """Search Naukri for companies hiring in the specified location, format, and domain"""
        try:
            logger.info(f"Searching Naukri for {company_format} companies hiring in {location} for {domain} roles")
            self.driver.get(f"https://www.naukri.com/jobs-in-{location.replace(' ', '-')}?keywordSuggestion={domain.replace(' ', '%20')}")
            
            time.sleep(3)
            
            # Handle potential pop-ups
            try:
                close_buttons = self.driver.find_elements(By.CSS_SELECTOR, ".crossIcon")
                for button in close_buttons:
                    button.click()
                    time.sleep(0.5)
            except:
                logger.debug("No popups found on Naukri")
            
            # Extract company names from job listings
            companies = []
            company_elements = self.driver.find_elements(By.CSS_SELECTOR, ".orgName")
            
            unique_companies = set()
            for company_elem in company_elements[:10]:  # Limit to first 10 companies
                try:
                    company_name = company_elem.text.strip()
                    if company_name and company_name not in unique_companies:
                        unique_companies.add(company_name)
                        
                        # Try to get the job title and location
                        try:
                            job_elem = company_elem.find_element(By.XPATH, "../../a")
                            job_title = job_elem.find_element(By.CSS_SELECTOR, ".title").text.strip()
                            job_location = job_elem.find_element(By.CSS_SELECTOR, ".location").text.strip()
                        except:
                            job_title = f"{domain} role"
                            job_location = location
                        
                        # Get company profile URL
                        company_url = f"https://www.naukri.com/companies/{company_name.lower().replace(' ', '-')}"
                        
                        companies.append({
                            "name": company_name,
                            "url": company_url,
                            "description": f"{company_format} company hiring {domain} roles in {location}",
                            "source": "Naukri",
                            "location": job_location,
                            "format": company_format,
                            "domain": domain,
                            "job_title": job_title,
                            "scrape_date": self.scrape_date
                        })
                except Exception as e:
                    logger.warning(f"Error extracting Naukri company: {str(e)}")
            
            logger.info(f"Found {len(companies)} companies from Naukri")
            return companies
            
        except Exception as e:
            logger.error(f"Error during Naukri search for companies: {str(e)}")
            return []

    def search_unstop_for_companies(self, location: str, company_format: str, domain: str) -> List[Dict[str, str]]:
        """Search Unstop for companies hiring in the specified location, format, and domain"""
        try:
            logger.info(f"Searching Unstop for {company_format} companies hiring in {location} for {domain} roles")
            self.driver.get(f"https://unstop.com/jobs?filters=location={location.replace(' ', '%20')}")
            
            time.sleep(3)
            
            # Extract company names from job listings
            companies = []
            job_cards = self.driver.find_elements(By.CSS_SELECTOR, ".job-card")
            
            unique_companies = set()
            for job_card in job_cards[:10]:  # Limit to first 10 job cards
                try:
                    # Get company name
                    company_elem = job_card.find_element(By.CSS_SELECTOR, ".company-name")
                    company_name = company_elem.text.strip()
                    
                    if company_name and company_name not in unique_companies:
                        unique_companies.add(company_name)
                        
                        # Try to get the job title
                        try:
                            title_elem = job_card.find_element(By.CSS_SELECTOR, ".job-title")
                            job_title = title_elem.text.strip()
                        except:
                            job_title = f"{domain} role"
                        
                        # Try to get location info
                        try:
                            location_elem = job_card.find_element(By.CSS_SELECTOR, ".location")
                            detailed_location = location_elem.text.strip()
                        except:
                            detailed_location = location
                        
                        # Try to get company URL
                        try:
                            url_elem = job_card.find_element(By.CSS_SELECTOR, "a")
                            url = url_elem.get_attribute("href")
                        except:
                            url = f"https://unstop.com/companies/{company_name.lower().replace(' ', '-')}"
                        
                        companies.append({
                            "name": company_name,
                            "url": url,
                            "description": f"{company_format} company hiring {domain} roles in {location}",
                            "source": "Unstop",
                            "location": detailed_location,
                            "format": company_format,
                            "domain": domain,
                            "job_title": job_title,
                            "scrape_date": self.scrape_date
                        })
                except Exception as e:
                    logger.warning(f"Error extracting Unstop company: {str(e)}")
            
            logger.info(f"Found {len(companies)} companies from Unstop")
            return companies
            
        except Exception as e:
            logger.error(f"Error during Unstop search for companies: {str(e)}")
            return []

    def search_internshala_for_companies(self, location: str, company_format: str, domain: str) -> List[Dict[str, str]]:
        """Search Internshala for companies hiring in the specified location, format, and domain"""
        try:
            logger.info(f"Searching Internshala for {company_format} companies hiring in {location} for {domain} roles")
            self.driver.get(f"https://internshala.com/jobs/{domain.replace(' ', '-')}/jobs-in-{location.replace(' ', '-')}")
            
            time.sleep(3)
            
            # Extract company names from job listings
            companies = []
            company_elements = self.driver.find_elements(By.CSS_SELECTOR, ".company_name")
            
            unique_companies = set()
            for company_elem in company_elements[:10]:  # Limit to first 10 companies
                try:
                    company_name = company_elem.text.strip()
                    if company_name and company_name not in unique_companies:
                        unique_companies.add(company_name)
                        
                        # Get containing job card
                        job_card = company_elem.find_element(By.XPATH, "../..")
                        
                        # Try to get the job title
                        try:
                            title_elem = job_card.find_element(By.CSS_SELECTOR, ".profile")
                            job_title = title_elem.text.strip()
                        except:
                            job_title = f"{domain} role"
                        
                        # Try to get location info
                        try:
                            location_elem = job_card.find_element(By.CSS_SELECTOR, ".location_link")
                            detailed_location = location_elem.text.strip()
                        except:
                            detailed_location = location
                        
                        companies.append({
                            "name": company_name,
                            "url": f"https://internshala.com/company/{company_name.lower().replace(' ', '-')}",
                            "description": f"{company_format} company hiring {domain} roles in {location}",
                            "source": "Internshala",
                            "location": detailed_location,
                            "format": company_format,
                            "domain": domain,
                            "job_title": job_title,
                            "scrape_date": self.scrape_date
                        })
                except Exception as e:
                    logger.warning(f"Error extracting Internshala company: {str(e)}")
            
            logger.info(f"Found {len(companies)} companies from Internshala")
            return companies
            
        except Exception as e:
            logger.error(f"Error during Internshala search for companies: {str(e)}")
            return []

    def search_cutshort_for_companies(self, location: str, company_format: str, domain: str) -> List[Dict[str, str]]:
        """Search CutShort for companies hiring in the specified location, format, and domain"""
        try:
            logger.info(f"Searching CutShort for {company_format} companies hiring in {location} for {domain} roles")
            self.driver.get(f"https://cutshort.io/jobs/{domain.replace(' ', '-')}-jobs-in-{location.replace(' ', '-')}")
            
            time.sleep(3)
            
            # Extract company names from job listings
            companies = []
            job_cards = self.driver.find_elements(By.CSS_SELECTOR, ".job-list-card")
            
            unique_companies = set()
            for job_card in job_cards[:10]:  # Limit to first 10 job cards
                try:
                    # Get company name
                    company_elem = job_card.find_element(By.CSS_SELECTOR, ".company-name")
                    company_name = company_elem.text.strip()
                    
                    if company_name and company_name not in unique_companies:
                        unique_companies.add(company_name)
                        
                        # Try to get the job title
                        try:
                            title_elem = job_card.find_element(By.CSS_SELECTOR, ".job-title")
                            job_title = title_elem.text.strip()
                        except:
                            job_title = f"{domain} role"
                        
                        # Try to get the URL
                        try:
                            url_elem = job_card.find_element(By.CSS_SELECTOR, "a")
                            url = url_elem.get_attribute("href")
                        except:
                            url = f"https://cutshort.io/company/{company_name.lower().replace(' ', '-')}"
                        
                        companies.append({
                            "name": company_name,
                            "url": url,
                            "description": f"{company_format} company hiring {domain} roles in {location}",
                            "source": "CutShort",
                            "location": location,
                            "format": company_format,
                            "domain": domain,
                            "job_title": job_title,
                            "scrape_date": self.scrape_date
                        })
                except Exception as e:
                    logger.warning(f"Error extracting CutShort company: {str(e)}")
            
            logger.info(f"Found {len(companies)} companies from CutShort")
            return companies
            
        except Exception as e:
            logger.error(f"Error during CutShort search for companies: {str(e)}")
            return []

    def search_indeed_for_companies(self, location: str, company_format: str, domain: str) -> List[Dict[str, str]]:
        try:
            logger.info(f"Searching Indeed for {company_format} companies hiring in {location} for {domain} roles")
            url = f"https://www.indeed.com/jobs?q={domain.replace(' ', '+')}&l={location.replace(' ', '+')}"
            self.load_page_with_retry(url)
        
        # Wait for company elements
            WebDriverWait(self.driver, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR, "span[data-testid='company-name']")))
            company_elements = self.driver.find_elements(By.CSS_SELECTOR, "span[data-testid='company-name']")
        
            if not company_elements:
                logger.warning("No company elements found on Indeed with selector 'span[data-testid='company-name']'")
        
            companies = []
            unique_companies = set()
            for company_elem in company_elements[:10]:
                try:
                    company_name = company_elem.text.strip()
                    if company_name and company_name not in unique_companies:
                        unique_companies.add(company_name)
                    
                        try:
                            url_elem = company_elem.find_element(By.XPATH, "./ancestor::a")
                            url = url_elem.get_attribute("href")
                        except:
                            url = f"https://www.indeed.com/cmp/{company_name.lower().replace(' ', '-')}"
                    
                        companies.append({
                            "name": company_name,
                            "url": url,
                            "description": f"{company_format} company hiring {domain} roles in {location}",
                            "source": "Indeed Jobs",
                            "location": location,
                            "format": company_format,
                            "domain": domain,
                            "scrape_date": self.scrape_date
                    })
                except Exception as e:
                    logger.warning(f"Error extracting Indeed company: {str(e)}")
        
            logger.info(f"Found {len(companies)} companies from Indeed")
            return companies
        except Exception as e:
            logger.error(f"Error during Indeed search for companies: {str(e)}")
            return []
        
    def search_glassdoor_for_companies(self, location: str, company_format: str, domain: str) -> List[Dict[str, str]]:
        """Search Glassdoor for companies hiring in the specified location, format, and domain"""
        try:
            logger.info(f"Searching Glassdoor for {company_format} companies hiring in {location} for {domain} roles")
            self.driver.get(f"https://www.glassdoor.com/Job/jobs.htm?sc.keyword={domain.replace(' ', '+')}&locT=C&locId=1146821&suggestCount=0&suggestChosen=false&clickSource=searchBtn&typedKeyword={domain.replace(' ', '+')}&locName={location.replace(' ', '+')}")
            
            time.sleep(3)
            
            # Extract company names from job listings
            companies = []
            company_elements = self.driver.find_elements(By.CSS_SELECTOR, "div.jobHeader")
            
            unique_companies = set()
            for company_elem in company_elements[:10]:  # Limit to first 10 companies
                try:
                    company_name = company_elem.text.strip()
                    if company_name and company_name not in unique_companies:
                        unique_companies.add(company_name)
                        
                        # Try to get the company URL
                        try:
                            url_elem = company_elem.find_element(By.XPATH, "./a")
                            url = url_elem.get_attribute("href")
                        except:
                            url = f"https://www.glassdoor.com/Overview/Working-at-{company_name.lower().replace(' ', '-')}-EI_IE*.htm"
                        
                        companies.append({
                            "name": company_name,
                            "url": url,
                            "description": f"{company_format} company hiring {domain} roles in {location}",
                            "source": "Glassdoor Jobs",
                            "location": location,
                            "format": company_format,
                            "domain": domain,
                            "scrape_date": self.scrape_date  # Add scrape date
                        })
                except Exception as e:
                    logger.warning(f"Error extracting Glassdoor company: {str(e)}")
            
            logger.info(f"Found {len(companies)} companies from Glassdoor")
            return companies
            
        except Exception as e:
            logger.error(f"Error during Glassdoor search for companies: {str(e)}")
            return []
    
    def extract_contact_info(self, page_source: str) -> Dict[str, str]:
        """Extracts company contact details like email, phone, LinkedIn, and website."""
        contact_info = {"email": "N/A", "phone": "N/A", "linkedin": "N/A", "website": "N/A"}

        soup = BeautifulSoup(page_source, "html.parser")
        text = soup.get_text()

        # Extract email (Ignore common personal domains)
        email_pattern = r'[a-zA-Z0-9._%+-]+@(?!gmail\.com|yahoo\.com|hotmail\.com)[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        emails = re.findall(email_pattern, text)
        contact_info["email"] = emails[0] if emails else "N/A"

        # Extract phone numbers (Improved validation)
        phone_pattern = r'\+?\d{1,4}[-.\s]?\(?\d{2,5}\)?[-.\s]?\d{3}[-.\s]?\d{4,6}'
        phones = re.findall(phone_pattern, text)
        valid_phones = [phone for phone in phones if len(re.sub(r'\D', '', phone)) >= 10]
        contact_info["phone"] = valid_phones[0] if valid_phones else "N/A"

        # Extract LinkedIn profile
        linkedin_link = soup.find("a", href=re.compile(r"linkedin.com/company/"))
        if linkedin_link:
            contact_info["linkedin"] = linkedin_link["href"]

        # Extract website (Filter out social media links)
        website_links = [a["href"] for a in soup.find_all("a", href=True) if "http" in a["href"]]
        valid_sites = [site for site in website_links if not re.search(r"(facebook|twitter|instagram|youtube)", site)]
        contact_info["website"] = valid_sites[0] if valid_sites else "N/A"

        return contact_info

    def get_company_details(self, company: Dict[str, str]) -> Dict[str, str]:
        """Get detailed information about a company including contact details and job openings"""
        try:
            logger.info(f"Getting details for company: {company['name']}")
            
            # Start with the base company information
            detailed_company = company.copy()
            
            # Check if contact_info is already present
            if not detailed_company.get("contact_info"):
                detailed_company["contact_info"] = {}
            
            # Initialize job_openings if not present
            if not detailed_company.get("job_openings"):
                detailed_company["job_openings"] = []
            
            # Try to visit the company website or LinkedIn page
            try:
                self.driver.get(company["url"])
                time.sleep(3)
                
                # Extract contact information
                contact_info = self.extract_contact_info(self.driver.page_source)
                
                # Update the company's contact information
                for key, value in contact_info.items():
                    if value:  # Only update if we found something
                        detailed_company["contact_info"][key] = value
            except Exception as e:
                logger.warning(f"Error visiting company URL: {str(e)}")
            
            # If we don't have email yet, try searching for company email
            if not detailed_company["contact_info"].get("email"):
                self.search_company_email(detailed_company)
            
            # If we don't have a phone number, try additional search
            if not detailed_company["contact_info"].get("phone"):
                self.search_company_phone(detailed_company)
            
            # Try to find job openings
            job_openings = self.extract_job_openings(company["name"], company["location"], company["domain"])
            if job_openings:
                detailed_company["job_openings"].extend(job_openings)
            
            # Add LinkedIn ID if it's not already there
            if not detailed_company.get("linkedin_id") and "url" in company and "linkedin.com" in company["url"]:
                try:
                    detailed_company["linkedin_id"] = company["url"].split('/')[-1]
                except:
                    pass
            
            return detailed_company
            
        except Exception as e:
            logger.error(f"Error getting details for company {company['name']}: {str(e)}")
            return company
    
    def search_company_email(self, company: Dict[str, str]):
        """Search for company email address using Google."""
        try:
            search_query = f"{company['name']} contact email {company['location']}"
            self.driver.get(f"https://www.google.com/search?q={search_query.replace(' ', '+')}")
            time.sleep(2)

            soup = BeautifulSoup(self.driver.page_source, "html.parser")
            email = soup.find(text=re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"))
            if email:
                company["contact_info"]["email"] = email.strip()
        except Exception as e:
            logger.warning(f"Error searching for company email: {str(e)}")
    
    def search_company_phone(self, company: Dict[str, str]):
        """Search for company phone number using Google"""
        try:
            search_query = f"{company['name']} contact phone number {company['location']}"
            self.driver.get(f"https://www.google.com/search?q={search_query.replace(' ', '+')}")
            time.sleep(2)
            
            # Look for phone patterns in search results
            phone_patterns = [
                r'(?:\+91|91)?[-\s]?[6-9]\d{9}',  # Indian mobile numbers
                r'(?:\+\d{1,3}[-.\s]?)?\(?\d{3,5}\)?[-.\s]?\d{3}[-.\s]?\d{4}',  # Generic pattern
                r'(?:\+\d{1,3}[-.\s]?)?\d{3}[-.\s]?\d{3}[-.\s]?\d{4}'  # Another common format
            ]
            
            page_text = self.driver.page_source
            
            for pattern in phone_patterns:
                phones = re.findall(pattern, page_text)
                if phones:
                    company["contact_info"]["phone"] = phones[0].strip()
                    break
        except Exception as e:
            logger.warning(f"Error searching for company phone: {str(e)}")
    
    def search_company_contact_with_requests(self, company_name):
        """Search for company contact info using requests library"""
        import requests
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Referer': 'https://www.google.com/',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Cache-Control': 'max-age=0',
        }
        
        query = f"{company_name} contact email phone address"
        url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
        
        try:
            # Add random delay before request
            import random
            time.sleep(random.uniform(1, 3))
            response = requests.get(url, headers=headers, timeout=10)
            soup = BeautifulSoup(response.text, "html.parser")
            return self.extract_contact_info(soup.prettify())
        except Exception as e:
            logger.error(f"Error in requests approach: {str(e)}")
            return {}
    def search_company_contact_with_google(self, company_name: str) -> Dict[str, str]:
        try:
            search_query = f"{company_name} contact email phone"
            self.driver.get(f"https://www.google.com/search?q={search_query.replace(' ', '+')}")
            time.sleep(2)
            
            # Extract email and phone from search results
            page_source = self.driver.page_source
            email_pattern = r'[a-zA-Z0-9._%+-]+@(?!gmail\.com|yahoo\.com|hotmail\.com)[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
            phone_pattern = r'\+?\d{1,4}[-.\s]?\(?\d{2,5}\)?[-.\s]?\d{3}[-.\s]?\d{4,6}'
            
            emails = re.findall(email_pattern, page_source)
            phones = re.findall(phone_pattern, page_source)
            
            return {
                "email": emails[0] if emails else "N/A",
                "phone": phones[0] if phones else "N/A"
            }
        except Exception as e:
            logger.warning(f"Error searching for company contact with Google: {str(e)}")
            return {"email": "N/A", "phone": "N/A"}

    def extract_job_openings(self, company_name: str, location: str, domain: str) -> List[Dict[str, str]]:
        try:
            search_query = f"{company_name} {domain} jobs in {location}"
            url = f"https://www.indeed.com/jobs?q={company_name.replace(' ', '+')}+{domain.replace(' ', '+')}&l={location.replace(' ', '+')}"
            self.load_page_with_retry(url)
        
        # Wait for job cards
            WebDriverWait(self.driver, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR, "div.job_seen_beacon")))
            job_cards = self.driver.find_elements(By.CSS_SELECTOR, "div.job_seen_beacon")
        
            job_openings = []
            for card in job_cards[:3]:
                try:
                    job_title_elem = card.find_element(By.CSS_SELECTOR, "h2.jobTitle")
                    job_title = job_title_elem.text
                
                    company_elem = card.find_element(By.CSS_SELECTOR, "span[data-testid='company-name']")
                    card_company = company_elem.text
                
                    if company_name.lower() in card_company.lower():
                        try:
                            location_elem = card.find_element(By.CSS_SELECTOR, "div.companyLocation")
                            job_location = location_elem.text
                        except:
                            job_location = location
                    
                        try:
                            description_elem = card.find_element(By.CSS_SELECTOR, "div.job-snippet")
                            description = description_elem.text
                        except:
                            description = "No description available"
                    
                        try:
                            date_elem = card.find_element(By.CSS_SELECTOR, "span.date")
                            posted_date = date_elem.text
                        except:
                            posted_date = "N/A"
                    
                        if "30+" not in posted_date and "30" not in posted_date:
                            job_openings.append({
                                "title": job_title,
                                "location": job_location,
                                "description": description,
                                "posted_date": posted_date
                        })
                except Exception as e:
                    logger.warning(f"Error extracting job opening: {str(e)}")
        
            return job_openings
        except Exception as e:
            logger.error(f"Error extracting job openings: {str(e)}")
            return []

    
    def close(self):
        """Safely close the browser"""
        try:
            if hasattr(self, 'driver'):    
                self.driver.quit()
                logger.info("Chrome driver closed successfully")
        except Exception as e:
            logger.error(f"Error closing Chrome driver: {str(e)}")
    def search_companies_hiring(self, location: str, company_format: str, domain: str) -> List[Dict[str, str]]:
        """Search for companies hiring in the specified location, format, and domain across multiple platforms"""
        company_listings = []
        
        # Search Google for companies
        companies_from_google = self.search_google_for_companies(location, company_format, domain)
        company_listings.extend(companies_from_google)
        
        # Search LinkedIn for companies
        companies_from_linkedin = self.search_linkedin_for_companies(location, company_format, domain)
        company_listings.extend(companies_from_linkedin)
        
        # Search Indeed for companies
        companies_from_indeed = self.search_indeed_for_companies(location, company_format, domain)
        company_listings.extend(companies_from_indeed)
        
        # Search Glassdoor for companies
        companies_from_glassdoor = self.search_glassdoor_for_companies(location, company_format, domain)
        company_listings.extend(companies_from_glassdoor)
        
        # NEW PLATFORMS
        
        # Search Naukri for companies
        companies_from_naukri = self.search_naukri_for_companies(location, company_format, domain)
        company_listings.extend(companies_from_naukri)
        
        # Search Unstop for companies
        companies_from_unstop = self.search_unstop_for_companies(location, company_format, domain)
        company_listings.extend(companies_from_unstop)
        
        # Search Internshala for companies
        companies_from_internshala = self.search_internshala_for_companies(location, company_format, domain)
        company_listings.extend(companies_from_internshala)
        
        # Search CutShort for companies
        companies_from_cutshort = self.search_cutshort_for_companies(location, company_format, domain)
        company_listings.extend(companies_from_cutshort)
        
        # Remove duplicates based on company name
        unique_companies = {}
        for company in company_listings:
            if company['name'] not in unique_companies:
                unique_companies[company['name']] = company
        
        return list(unique_companies.values())
        

def main():
    scraper = None
    try:
        # Get location, company format, and domain from user
        location = input("Enter the location to search for hiring companies: ")
        company_format = input("Enter the company format (e.g., service, product, startup): ")
        domain = input("Enter the domain (e.g., software developer, fullstack, AI-based): ")
        
        # Initialize scraper
        scraper = HiringDetailsScraper()
        
        # Search for companies hiring
        logger.info(f"Searching for {company_format} companies hiring in {location} for {domain} roles")
        print(f"Searching for {company_format} companies hiring in {location} for {domain} roles... This may take a few minutes.")
        companies = scraper.search_companies_hiring(location, company_format, domain)
        
        if not companies:
            logger.warning("No companies found")
            print("No companies found. Please try a different location, format, or domain.")
            return
            
        logger.info(f"Found {len(companies)} companies")
        print(f"Found {len(companies)} {company_format} companies hiring in {location} for {domain} roles")
        
        # Get detailed information for each company
        print("\nGathering detailed information for each company... This may take some time.")
        detailed_companies = []
        for i, company in enumerate(companies):
            print(f"Processing company {i+1}/{len(companies)}: {company['name']}")
            detailed_company = scraper.get_company_details(company)
            detailed_companies.append(detailed_company)
        
        # Replace the original companies list with detailed information
        companies = detailed_companies
        
        # Display company details
        for company in companies:
            print(f"\nCompany: {company['name']}")
            print(f"Source: {company['source']}")
            print(f"Description: {company['description']}")
            print(f"Scrape Date: {company['scrape_date']}")
            
            # Display LinkedIn ID if available
            if company.get('linkedin_id'):
                print(f"LinkedIn ID: {company['linkedin_id']}")
                
            if company.get("contact_info"):
                print("Contact Info:")
                print(f"  Email: {company['contact_info'].get('email', 'N/A')}")
                print(f"  Phone: {company['contact_info'].get('phone', 'N/A')}")
                print(f"  Address: {company['contact_info'].get('address', 'N/A')}")
                if company['contact_info'].get('linkedin'):
                    print(f"  LinkedIn: {company['contact_info'].get('linkedin')}")
                if company['contact_info'].get('website'):
                    print(f"  Website: {company['contact_info'].get('website')}")
                    
            if company.get("job_openings"):
                print("Job Openings:")
                for job in company["job_openings"]:
                    print(f"  - {job['title']} ({job['location']})")
                    print(f"    Description: {job['description']}")
                    print(f"    Posted Date: {job['posted_date']}")
        
        # Ask user if they want to export the data
        export_choice = input("\nDo you want to export the data? (yes/no): ").lower()
        if export_choice in ['yes', 'y']:
            format_choice = input("Export format (csv/json): ").lower()
            scraper.export_company_data(companies, format_choice)
        
    except Exception as e:
        logger.error(f"An error occurred: {str(e)}")
        print(f"An error occurred: {str(e)}")
    finally:
        if scraper:
            scraper.close()
if __name__ == "__main__":
    main()