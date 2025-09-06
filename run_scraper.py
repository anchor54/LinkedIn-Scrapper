#!/usr/bin/env python3
"""
Simple script to run the LinkedIn scraper with user-friendly options
"""

import os
import sys
from linkedin_scraper import LinkedInScraper

def main():
    print("🔗 LinkedIn Posts Scraper")
    print("=" * 50)
    
    # Check if .env file exists
    if not os.path.exists('.env'):
        print("❌ Configuration file not found!")
        print("Please copy 'config.env.example' to '.env' and add your LinkedIn credentials.")
        print("\nSteps:")
        print("1. cp config.env.example .env")
        print("2. Edit .env with your LinkedIn email and password")
        print("3. Run this script again")
        return
    
    # Ask user for preferences
    print("\n📋 Configuration Options:")
    
    # Headless mode
    headless_input = input("Run in headless mode? (y/N): ").lower().strip()
    headless = headless_input in ['y', 'yes']
    
    # Chrome profile usage
    profile_input = input("Use existing Chrome profile/session? (Y/n): ").lower().strip()
    use_existing_profile = profile_input not in ['n', 'no']
    
    # Max posts
    max_posts_input = input("Maximum number of posts to scrape (default: 50): ").strip()
    try:
        max_posts = int(max_posts_input) if max_posts_input else 50
    except ValueError:
        max_posts = 50
        print("Invalid input, using default: 50 posts")
    
    # Output format
    format_input = input("Output format (json/csv, default: json): ").lower().strip()
    output_format = format_input if format_input in ['json', 'csv'] else 'json'
    
    # Content filtering
    filter_input = input("Enable backend job filtering with OpenAI? (y/N): ").lower().strip()
    enable_filtering = filter_input in ['y', 'yes']
    
    print(f"\n🚀 Starting scraper with:")
    print(f"   - Headless mode: {'Yes' if headless else 'No'}")
    print(f"   - Use existing Chrome profile: {'Yes' if use_existing_profile else 'No'}")
    print(f"   - Max posts: {max_posts}")
    print(f"   - Output format: {output_format}")
    print(f"   - Backend job filtering: {'Yes' if enable_filtering else 'No'}")
    
    # Update environment variables
    os.environ['MAX_POSTS'] = str(max_posts)
    os.environ['OUTPUT_FORMAT'] = output_format
    os.environ['ENABLE_CONTENT_FILTERING'] = 'true' if enable_filtering else 'false'
    os.environ['FILTER_BACKEND_JOBS'] = 'true' if enable_filtering else 'false'
    
    try:
        # Create and run scraper
        scraper = LinkedInScraper(headless=headless)
        scraper.run(use_existing_profile=use_existing_profile, use_existing_session=use_existing_profile)
        
        print("\n✅ Scraping completed successfully!")
        print("Check the output files and logs for results.")
        
    except KeyboardInterrupt:
        print("\n⏹️  Scraping interrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        print("Check the log file for more details.")

if __name__ == "__main__":
    main()
