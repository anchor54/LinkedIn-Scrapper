#!/usr/bin/env python3
"""
LinkedIn Posts Scraper
A comprehensive tool to scrape LinkedIn posts with proper authentication and data extraction.
"""

import os
import json
import csv
import time
import logging
from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from fake_useragent import UserAgent
from dotenv import load_dotenv
import openai

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('linkedin_scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class LinkedInPost:
    """Data class for LinkedIn post structure"""
    post_id: str
    author_name: str
    author_title: str
    author_company: str
    post_content: str
    post_time: str
    likes_count: int
    comments_count: int
    shares_count: int
    post_url: str
    hashtags: List[str]
    mentions: List[str]
    media_type: str
    media_url: str
    scraped_at: str

class LinkedInScraper:
    """Main LinkedIn scraper class"""
    
    def __init__(self, headless: bool = False):
        self.driver = None
        self.wait = None
        self.headless = headless
        self.posts_data = []
        
        # Configuration from environment variables
        self.email = os.getenv('LINKEDIN_EMAIL')
        self.password = os.getenv('LINKEDIN_PASSWORD')
        self.max_posts = int(os.getenv('MAX_POSTS', 100))
        self.scroll_pause_time = int(os.getenv('SCROLL_PAUSE_TIME', 3))
        self.page_load_timeout = int(os.getenv('PAGE_LOAD_TIMEOUT', 30))
        self.output_format = os.getenv('OUTPUT_FORMAT', 'json')
        self.output_file = os.getenv('OUTPUT_FILE', 'linkedin_posts')
        self.use_existing_profile = os.getenv('USE_EXISTING_PROFILE', 'true').lower() == 'true'
        self.use_existing_session = os.getenv('USE_EXISTING_SESSION', 'true').lower() == 'true'
        
        # OpenAI configuration
        self.openai_api_key = os.getenv('OPENAI_API_KEY')
        self.enable_content_filtering = os.getenv('ENABLE_CONTENT_FILTERING', 'false').lower() == 'true'
        self.filter_backend_jobs = os.getenv('FILTER_BACKEND_JOBS', 'false').lower() == 'true'
        
        # Initialize OpenAI client if API key is provided
        if self.openai_api_key and self.enable_content_filtering:
            try:
                self.openai_client = openai.OpenAI(api_key=self.openai_api_key)
                logger.info("OpenAI client initialized for content filtering")
            except Exception as e:
                logger.error(f"Failed to initialize OpenAI client: {e}")
                self.openai_client = None
        else:
            self.openai_client = None
            if self.enable_content_filtering:
                logger.warning("Content filtering enabled but OpenAI API key not provided")
        
        # Only require credentials if not using existing session
        if not self.use_existing_session and (not self.email or not self.password):
            raise ValueError("LinkedIn credentials not found in environment variables")
    
    def check_chrome_availability(self):
        """Check if Google Chrome is available on the system"""
        import shutil
        chrome_paths = [
            '/usr/bin/google-chrome',
            '/usr/bin/google-chrome-stable',
            '/usr/bin/chromium-browser',
            '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',  # macOS
            'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',  # Windows
            'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',  # Windows
        ]
        
        for path in chrome_paths:
            if shutil.which(path) or os.path.exists(path):
                if 'chromium' in path.lower():
                    logger.warning(f"Found Chromium at {path}, but Google Chrome is preferred")
                else:
                    logger.info(f"Found Google Chrome at {path}")
                return True
        
        logger.warning("Google Chrome not found, will attempt to use system default")
        return False

    def setup_driver(self, use_existing_profile=True):
        """Initialize Chrome driver with proper options"""
        try:
            # Check Chrome availability
            self.check_chrome_availability()
            chrome_options = Options()
            
            if self.headless:
                chrome_options.add_argument('--headless')
            
            # Use existing Chrome profile if requested
            if use_existing_profile:
                import os
                import glob
                
                # Find Chrome user data directory - prioritize Google Chrome over Chromium
                possible_paths = [
                    os.path.expanduser("~/.config/google-chrome"),  # Linux - Google Chrome (preferred)
                    os.path.expanduser("~/Library/Application Support/Google/Chrome"),  # macOS - Google Chrome
                    os.path.expanduser("~/AppData/Local/Google/Chrome/User Data"),  # Windows - Google Chrome
                    os.path.expanduser("~/.config/chromium"),  # Linux - Chromium (fallback only)
                ]
                
                chrome_user_data = None
                for path in possible_paths:
                    if os.path.exists(path):
                        chrome_user_data = path
                        logger.info(f"Found Chrome profile at: {path}")
                        break
                
                if chrome_user_data:
                    chrome_options.add_argument(f"--user-data-dir={chrome_user_data}")
                    if "chromium" in chrome_user_data.lower():
                        logger.warning("Using Chromium profile instead of Google Chrome")
                    else:
                        logger.info(f"Using Google Chrome profile from: {chrome_user_data}")
                else:
                    logger.warning("Chrome user data directory not found, using default profile")
            
            # Anti-detection measures
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # Additional options for better compatibility
            chrome_options.add_argument('--disable-web-security')
            chrome_options.add_argument('--allow-running-insecure-content')
            chrome_options.add_argument('--disable-extensions')
            chrome_options.add_argument('--disable-plugins')
            chrome_options.add_argument('--disable-images')  # Faster loading
            
            # Fix for DevToolsActivePort error
            import random
            debug_port = random.randint(9223, 9999)
            chrome_options.add_argument(f'--remote-debugging-port={debug_port}')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--no-first-run')
            chrome_options.add_argument('--no-default-browser-check')
            chrome_options.add_argument('--disable-default-apps')
            chrome_options.add_argument('--disable-features=VizDisplayCompositor')
            
            # Handle profile conflicts
            if use_existing_profile:
                chrome_options.add_argument('--disable-background-timer-throttling')
                chrome_options.add_argument('--disable-backgrounding-occluded-windows')
                chrome_options.add_argument('--disable-renderer-backgrounding')
            
            # Set desktop user agent to ensure desktop view
            desktop_user_agent = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            chrome_options.add_argument(f'--user-agent={desktop_user_agent}')
            
            # Force desktop viewport
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--start-maximized')
            
            # Initialize driver - force Google Chrome
            service = Service(ChromeDriverManager(chrome_type="google-chrome").install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            # Set window size to ensure desktop view (not mobile)
            self.driver.set_window_size(1920, 1080)  # Full HD resolution
            logger.info("Browser window set to desktop size (1920x1080)")
            
            # Maximize the browser window to full screen
            self.driver.maximize_window()
            logger.info("Browser window maximized to full screen")
            
            self.wait = WebDriverWait(self.driver, self.page_load_timeout)
            logger.info("Chrome driver initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize driver with existing profile: {str(e)}")
            if use_existing_profile:
                logger.info("Retrying without existing profile...")
                return self.setup_driver(use_existing_profile=False)
            else:
                raise
    
    def _ensure_desktop_mode(self):
        """Ensure the browser is in desktop mode"""
        try:
            # Set viewport size via JavaScript to ensure desktop mode
            self.driver.execute_script("window.resizeTo(1920, 1080);")
            self.driver.execute_script("Object.defineProperty(screen, 'width', {get: function() { return 1920; }});")
            self.driver.execute_script("Object.defineProperty(screen, 'height', {get: function() { return 1080; }});")
            logger.info("Desktop mode enforced via JavaScript")
        except Exception as e:
            logger.warning(f"Could not enforce desktop mode: {e}")

    def login(self, use_existing_session=True):
        """Login to LinkedIn or use existing session"""
        try:
            if use_existing_session:
                logger.info("Checking for existing LinkedIn session...")
                # Try to go directly to LinkedIn feed
                self.driver.get("https://www.linkedin.com/feed/")
                time.sleep(5)
                
                # Ensure desktop mode
                self._ensure_desktop_mode()
                
                # Check if we're already logged in by looking for feed elements
                try:
                    # Look for feed-specific elements that indicate we're logged in
                    feed_elements = self.driver.find_elements(By.CSS_SELECTOR, "[data-id*='urn:li:activity:'], .feed-shared-actor, .feed-shared-text")
                    if feed_elements:
                        logger.info("Already logged in to LinkedIn using existing session!")
                        return
                except NoSuchElementException:
                    pass
                
                # If we're not logged in, try the login page
                logger.info("No existing session found, attempting login...")
            
            logger.info("Starting LinkedIn login process...")
            self.driver.get("https://www.linkedin.com/login")
            
            # Wait for login form
            email_field = self.wait.until(
                EC.presence_of_element_located((By.ID, "username"))
            )
            password_field = self.driver.find_element(By.ID, "password")
            
            # Enter credentials
            email_field.send_keys(self.email)
            password_field.send_keys(self.password)
            
            # Click login button
            login_button = self.driver.find_element(By.XPATH, "//button[@type='submit']")
            login_button.click()
            
            # Wait for successful login (check for feed or profile)
            self.wait.until(
                lambda driver: "feed" in driver.current_url or "mynetwork" in driver.current_url
            )
            
            logger.info("Successfully logged in to LinkedIn")
            time.sleep(3)  # Additional wait for page to fully load
            
            # Ensure desktop mode after login
            self._ensure_desktop_mode()
            
        except TimeoutException:
            logger.error("Login timeout - check credentials or network connection")
            raise
        except Exception as e:
            logger.error(f"Login failed: {str(e)}")
            raise
    
    def scroll_and_load_posts(self):
        """Scroll through LinkedIn feed to load more posts"""
        logger.info(f"Starting to scroll and load posts (max: {self.max_posts})")
        
        last_height = self.driver.execute_script("return document.body.scrollHeight")
        posts_loaded = 0
        
        while posts_loaded < self.max_posts:
            # Scroll down
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(self.scroll_pause_time)
            
            # Count current posts using data-id with urn:li:activity pattern
            current_posts = self.driver.find_elements(By.CSS_SELECTOR, "[data-id*='urn:li:activity:']")
            posts_loaded = len(current_posts)
            
            logger.info(f"Loaded {posts_loaded} posts so far...")
            
            # Check if we've reached the bottom
            new_height = self.driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                logger.info("Reached bottom of page")
                break
            last_height = new_height
            
            # Safety check to prevent infinite scrolling
            if posts_loaded > self.max_posts * 2:
                logger.warning("Stopping scroll - too many posts loaded")
                break
    
    def extract_post_data(self, post_element) -> Optional[LinkedInPost]:
        """Extract data from a single post element"""
        try:
            # Get post ID from data-id attribute with urn:li:activity pattern
            post_data_id = post_element.get_attribute("data-id")
            if post_data_id and post_data_id.startswith("urn:li:activity:"):
                post_id = post_data_id.split(":")[-1]  # Extract the activity ID
            else:
                post_id = f"post_{int(time.time())}"
            
            # Author information
            author_name = ""
            author_title = ""
            author_company = ""
            
            try:
                author_element = post_element.find_element(By.CSS_SELECTOR, ".feed-shared-actor__name")
                author_name = author_element.text.strip()
            except NoSuchElementException:
                pass
            
            try:
                title_element = post_element.find_element(By.CSS_SELECTOR, ".feed-shared-actor__description")
                author_title = title_element.text.strip()
            except NoSuchElementException:
                pass
            
            # Post content - using the new method with fie-impression-container
            post_content = self._extract_feed_content_new_method(post_element)
            if not post_content:
                # Fallback to traditional method if new method fails
                post_content = self._extract_feed_content_fallback(post_element)
            
            # Post time
            post_time = ""
            try:
                time_element = post_element.find_element(By.CSS_SELECTOR, "time")
                post_time = time_element.get_attribute("datetime") or time_element.text.strip()
            except NoSuchElementException:
                pass
            
            # Engagement metrics
            likes_count = 0
            comments_count = 0
            shares_count = 0
            
            try:
                # Likes
                likes_element = post_element.find_element(By.CSS_SELECTOR, ".social-counts-reactions__count")
                likes_text = likes_element.text.strip()
                likes_count = self._extract_number(likes_text)
            except NoSuchElementException:
                pass
            
            try:
                # Comments
                comments_element = post_element.find_element(By.CSS_SELECTOR, ".social-counts-comments__count")
                comments_text = comments_element.text.strip()
                comments_count = self._extract_number(comments_text)
            except NoSuchElementException:
                pass
            
            # Extract hashtags and mentions
            hashtags = self._extract_hashtags(post_content)
            mentions = self._extract_mentions(post_content)
            
            # Media information
            media_type = "text"
            media_url = ""
            
            try:
                media_element = post_element.find_element(By.CSS_SELECTOR, ".feed-shared-image, .feed-shared-video")
                if "image" in media_element.get_attribute("class"):
                    media_type = "image"
                    try:
                        img_element = media_element.find_element(By.TAG_NAME, "img")
                        media_url = img_element.get_attribute("src")
                    except NoSuchElementException:
                        pass
                elif "video" in media_element.get_attribute("class"):
                    media_type = "video"
            except NoSuchElementException:
                pass
            
            # Post URL - try to construct from post ID or find direct link
            post_url = ""
            try:
                # First try to find a direct link to the post
                link_element = post_element.find_element(By.CSS_SELECTOR, "a[href*='/posts/']")
                post_url = link_element.get_attribute("href")
            except NoSuchElementException:
                # If no direct link, try to construct URL from post ID
                if post_data_id and post_data_id.startswith("urn:li:activity:"):
                    activity_id = post_data_id.split(":")[-1]
                    post_url = f"https://www.linkedin.com/feed/update/urn:li:activity:{activity_id}/"
                else:
                    pass
            
            return LinkedInPost(
                post_id=post_id,
                author_name=author_name,
                author_title=author_title,
                author_company=author_company,
                post_content=post_content,
                post_time=post_time,
                likes_count=likes_count,
                comments_count=comments_count,
                shares_count=shares_count,
                post_url=post_url,
                hashtags=hashtags,
                mentions=mentions,
                media_type=media_type,
                media_url=media_url,
                scraped_at=datetime.now().isoformat()
            )
            
        except Exception as e:
            logger.warning(f"Failed to extract post data: {str(e)}")
            return None
    
    def _extract_number(self, text: str) -> int:
        """Extract number from text like '1.2K', '500', etc."""
        if not text:
            return 0
        
        text = text.upper().replace(',', '')
        
        if 'K' in text:
            return int(float(text.replace('K', '')) * 1000)
        elif 'M' in text:
            return int(float(text.replace('M', '')) * 1000000)
        else:
            try:
                return int(text)
            except ValueError:
                return 0
    
    def _extract_hashtags(self, text: str) -> List[str]:
        """Extract hashtags from post content"""
        import re
        hashtags = re.findall(r'#\w+', text)
        return [tag[1:] for tag in hashtags]  # Remove # symbol
    
    def _extract_mentions(self, text: str) -> List[str]:
        """Extract mentions from post content"""
        import re
        mentions = re.findall(r'@\w+', text)
        return [mention[1:] for mention in mentions]  # Remove @ symbol
    
    def _extract_feed_content_new_method(self, post_element) -> str:
        """Extract feed content using the new fie-impression-container method"""
        try:
            # Find the fie-impression-container div
            impression_container = post_element.find_element(By.CSS_SELECTOR, "div.fie-impression-container")
            
            # Get all child elements
            child_elements = impression_container.find_elements(By.XPATH, "./*")
            
            # Check if we have at least 2 children (index 1 exists)
            if len(child_elements) > 1:
                # Get the second child element (index 1) for feed body
                feed_body_element = child_elements[1]
                content = feed_body_element.text.strip()
                logger.debug(f"Extracted content using new method: {content[:100]}...")
                return content
            else:
                logger.debug("fie-impression-container has insufficient children")
                return ""
                
        except (NoSuchElementException, IndexError) as e:
            logger.debug(f"New method failed: {e}")
            return ""
    
    def _extract_feed_content_fallback(self, post_element) -> str:
        """Fallback method to extract feed content using traditional selectors"""
        try:
            content_element = post_element.find_element(By.CSS_SELECTOR, ".feed-shared-text")
            content = content_element.text.strip()
            logger.debug(f"Extracted content using fallback method: {content[:100]}...")
            return content
        except NoSuchElementException:
            logger.debug("Fallback method also failed")
            return ""
    
    def _is_backend_hiring_post(self, post_content: str, author_name: str = "", author_title: str = "") -> bool:
        """Check if the post is about hiring for backend roles using OpenAI"""
        if not self.openai_client or not self.enable_content_filtering or not self.filter_backend_jobs:
            return True  # If filtering is disabled, include all posts
        
        if not post_content.strip():
            return False  # Skip empty posts
        
        try:
            # Prepare the content for analysis
            full_content = f"Author: {author_name}\nTitle: {author_title}\nContent: {post_content}"
            
            # Create the prompt for OpenAI
            prompt = f"""
            Analyze the following LinkedIn post to determine if it's about hiring for backend development roles.
            
            Backend roles include: Backend Developer, Backend Engineer, Server-side Developer, API Developer, 
            Database Developer, DevOps Engineer, Software Engineer (Backend), Full-stack Developer (with backend focus),
            Python Developer, Java Developer, Node.js Developer, .NET Developer, etc.
            
            Look for keywords like: hiring, job, position, opportunity, backend, server, API, database, 
            microservices, cloud, AWS, Azure, GCP, Python, Java, Node.js, .NET, etc.
            
            Post content:
            {full_content}
            
            Respond with only "YES" if this post is about hiring for backend roles, or "NO" if it's not.
            Be strict - only return YES for clear hiring posts about backend positions.
            """
            
            # Call OpenAI API with error handling
            if not self.openai_client:
                logger.warning("OpenAI client not available, including post by default")
                return True
                
            response = self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are an expert at analyzing LinkedIn posts to identify backend hiring opportunities. Be precise and only identify clear hiring posts for backend roles."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=10,
                temperature=0.1
            )
            
            result = response.choices[0].message.content.strip().upper()
            is_backend_hiring = result == "YES"
            
            logger.debug(f"OpenAI analysis result: {result} for post: {post_content[:50]}...")
            return is_backend_hiring
            
        except Exception as e:
            logger.warning(f"OpenAI analysis failed: {str(e)}. Including post by default.")
            return True  # Include post if analysis fails
    
    def _select_recent_feed(self):
        """Click ember39 button and select 'Recent' option from ember40 dropdown"""
        try:
            logger.info("Attempting to select 'Recent' feed option...")
            
            # Find and click the ember39 button
            ember39_button = self.wait.until(
                EC.element_to_be_clickable((By.ID, "ember39"))
            )
            ember39_button.click()
            logger.info("Clicked ember39 button")
            time.sleep(2)  # Wait for dropdown to appear
            
            # Find the ember40 dropdown container
            ember40_container = self.wait.until(
                EC.presence_of_element_located((By.ID, "ember40"))
            )
            
            # Find the ul element within ember40
            ul_element = ember40_container.find_element(By.TAG_NAME, "ul")
            
            # Find all li elements within the ul
            li_elements = ul_element.find_elements(By.TAG_NAME, "li")
            logger.info(f"Found {len(li_elements)} options in dropdown")
            
            # Look for the "Recent" option
            recent_option = None
            for li in li_elements:
                if li.text.strip() == "Recent":
                    recent_option = li
                    break
            
            if recent_option:
                recent_option.click()
                logger.info("Selected 'Recent' option from dropdown")
                time.sleep(2)  # Wait for feed to update
            else:
                logger.warning("'Recent' option not found in dropdown")
                # Log available options for debugging
                available_options = [li.text.strip() for li in li_elements]
                logger.info(f"Available options: {available_options}")
                
        except TimeoutException:
            logger.warning("Could not find ember39 button or ember40 dropdown - continuing without feed selection")
        except Exception as e:
            logger.warning(f"Error selecting recent feed: {str(e)} - continuing without feed selection")
    
    def scrape_posts(self):
        """Main method to scrape LinkedIn posts"""
        try:
            # Navigate to LinkedIn feed
            logger.info("Navigating to LinkedIn feed...")
            self.driver.get("https://www.linkedin.com/feed/")
            time.sleep(5)
            
            # Click the ember39 button to show feed options
            self._select_recent_feed()
            
            # Find all post elements using data-id with urn:li:activity pattern
            post_elements = self.driver.find_elements(By.CSS_SELECTOR, "[data-id*='urn:li:activity:']")
            logger.info(f"Found {len(post_elements)} post elements to process")
            
            # Extract data from each post
            filtered_count = 0
            for i, post_element in enumerate(post_elements[:self.max_posts]):
                logger.info(f"Processing post {i+1}/{min(len(post_elements), self.max_posts)}")
                
                post_data = self.extract_post_data(post_element)
                if post_data:
                    # Check if this is a backend hiring post
                    if self._is_backend_hiring_post(post_data.post_content, post_data.author_name, post_data.author_title):
                        self.posts_data.append(post_data)
                        logger.info(f"✅ Post {i+1} accepted: Backend hiring post")
                    else:
                        filtered_count += 1
                        logger.info(f"❌ Post {i+1} filtered out: Not a backend hiring post")
                
                # Small delay to avoid being too aggressive
                time.sleep(0.5)
            
            logger.info(f"Filtered out {filtered_count} non-backend hiring posts")
            
            logger.info(f"Successfully scraped {len(self.posts_data)} posts")

            # Scroll and load posts
            self.scroll_and_load_posts()
            
        except Exception as e:
            logger.error(f"Error during scraping: {str(e)}")
            raise
    
    def save_data(self):
        """Save scraped data to file"""
        if not self.posts_data:
            logger.warning("No data to save")
            return
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if self.output_format.lower() == 'json':
            filename = f"{self.output_file}_{timestamp}.json"
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump([asdict(post) for post in self.posts_data], f, indent=2, ensure_ascii=False)
            logger.info(f"Data saved to {filename}")
            
        elif self.output_format.lower() == 'csv':
            filename = f"{self.output_file}_{timestamp}.csv"
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                if self.posts_data:
                    writer = csv.DictWriter(f, fieldnames=asdict(self.posts_data[0]).keys())
                    writer.writeheader()
                    for post in self.posts_data:
                        writer.writerow(asdict(post))
            logger.info(f"Data saved to {filename}")
        
        else:
            logger.error(f"Unsupported output format: {self.output_format}")
    
    def run(self, use_existing_profile=None, use_existing_session=None):
        """Run the complete scraping process"""
        try:
            logger.info("Starting LinkedIn scraper...")
            
            # Use configuration values if not explicitly provided
            if use_existing_profile is None:
                use_existing_profile = self.use_existing_profile
            if use_existing_session is None:
                use_existing_session = self.use_existing_session
            
            # Setup and login
            self.setup_driver(use_existing_profile=use_existing_profile)
            self.login(use_existing_session=use_existing_session)
            
            # Scrape posts
            self.scrape_posts()
            
            # Save data
            self.save_data()
            
            logger.info("Scraping completed successfully!")
            
        except Exception as e:
            logger.error(f"Scraping failed: {str(e)}")
            raise
        finally:
            if self.driver:
                self.driver.quit()
                logger.info("Browser closed")

def main():
    """Main function to run the scraper"""
    try:
        # You can set headless=True to run without browser window
        scraper = LinkedInScraper(headless=False)
        scraper.run()  # Uses configuration from .env file
        
    except KeyboardInterrupt:
        logger.info("Scraping interrupted by user")
    except Exception as e:
        logger.error(f"Fatal error: {str(e)}")

if __name__ == "__main__":
    main()
