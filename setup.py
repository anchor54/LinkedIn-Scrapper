#!/usr/bin/env python3
"""
Setup script for LinkedIn Scraper
"""

import os
import subprocess
import sys

def install_requirements():
    """Install required packages"""
    print("📦 Installing required packages...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Packages installed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install packages: {e}")
        return False

def setup_config():
    """Setup configuration file"""
    if os.path.exists('.env'):
        print("✅ Configuration file already exists")
        return True
    
    if os.path.exists('config.env.example'):
        print("📝 Creating configuration file...")
        try:
            with open('config.env.example', 'r') as src:
                content = src.read()
            
            with open('.env', 'w') as dst:
                dst.write(content)
            
            print("✅ Configuration file created!")
            print("⚠️  Please edit .env file with your LinkedIn credentials")
            return True
        except Exception as e:
            print(f"❌ Failed to create configuration file: {e}")
            return False
    else:
        print("❌ config.env.example not found")
        return False

def main():
    print("🔗 LinkedIn Scraper Setup")
    print("=" * 40)
    
    # Install requirements
    if not install_requirements():
        return
    
    # Setup config
    if not setup_config():
        return
    
    print("\n🎉 Setup completed successfully!")
    print("\nNext steps:")
    print("1. Edit .env file with your LinkedIn credentials")
    print("2. Run: python run_scraper.py")
    print("   or: python linkedin_scraper.py")

if __name__ == "__main__":
    main()
