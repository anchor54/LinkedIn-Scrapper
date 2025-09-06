# LinkedIn Posts Scraper

A comprehensive Python tool to scrape LinkedIn posts with proper authentication, data extraction, and export functionality.

## Features

- 🔐 **Smart Authentication**: Login with credentials OR use existing Chrome profile/session
- 📊 **Comprehensive Data Extraction**: Extract posts, author info, engagement metrics, hashtags, and more
- 🎯 **Smart Scrolling**: Automatically scrolls through your LinkedIn feed to load more posts
- 💾 **Multiple Export Formats**: Save data as JSON or CSV
- 🛡️ **Anti-Detection**: Built-in measures to avoid detection
- 📝 **Detailed Logging**: Comprehensive logging for monitoring and debugging
- ⚙️ **Configurable**: Customizable settings via environment variables
- 🌐 **Chrome Profile Support**: Use your existing Chrome browser data for seamless login
- 🤖 **AI-Powered Filtering**: Use OpenAI to filter posts for specific job types (e.g., backend roles)

## Extracted Data

For each LinkedIn post, the scraper extracts:

- **Post Information**: Content, timestamp, post ID (from `data-id` attribute), URL
- **Author Details**: Name, title, company
- **Engagement Metrics**: Likes, comments, shares count
- **Content Analysis**: Hashtags, mentions
- **Media Information**: Type (text/image/video) and URLs
- **Metadata**: Scraping timestamp

### Post Identification

The scraper uses LinkedIn's `data-id` attribute with the pattern `urn:li:activity:*` to identify and extract unique post IDs. This ensures accurate post tracking and URL generation.

### Feed Content Extraction

The scraper uses an advanced method to extract feed content:

1. **Primary Method**: Uses `div.fie-impression-container` to find feed containers and extracts content from the second child element
2. **Fallback Method**: Uses traditional `.feed-shared-text` selector if the primary method fails

This dual approach ensures maximum compatibility with LinkedIn's changing interface structure.

### Feed Type Selection

The scraper automatically selects the "Recent" feed type for optimal post discovery:

1. **Button Detection**: Finds and clicks the ember39 button to open feed options
2. **Dropdown Navigation**: Locates the ember40 dropdown container
3. **Option Selection**: Selects the "Recent" option from the available feed types
4. **Graceful Fallback**: Continues scraping if feed selection fails

This ensures you get the most recent and relevant posts from your LinkedIn feed.

### AI-Powered Content Filtering

The scraper includes intelligent filtering using OpenAI's API to identify specific types of posts:

1. **Backend Job Filtering**: Automatically identifies posts about backend development roles
2. **Smart Analysis**: Uses GPT-3.5-turbo to analyze post content, author info, and context
3. **Precise Matching**: Looks for keywords like "hiring", "backend", "API", "database", etc.
4. **Configurable**: Can be enabled/disabled via environment variables

#### Supported Backend Roles:
- Backend Developer/Engineer
- Server-side Developer
- API Developer
- Database Developer
- DevOps Engineer
- Python/Java/Node.js/.NET Developer
- Full-stack Developer (with backend focus)

#### How It Works:
1. **Content Analysis**: Each post is analyzed by OpenAI for hiring intent and backend relevance
2. **Smart Filtering**: Only posts identified as backend hiring opportunities are saved
3. **Fallback Protection**: If AI analysis fails, posts are included by default
4. **Cost Efficient**: Uses minimal tokens with optimized prompts

## Installation

### Prerequisites

- Python 3.7 or higher
- Chrome browser installed
- LinkedIn account

### Setup

1. **Clone or download this repository**
   ```bash
   cd "LinkedIn Scrapper"
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure your settings**
   ```bash
   cp config.env.example .env
   ```
   
   Edit the `.env` file with your preferences:
   ```env
   # LinkedIn Credentials (only needed if not using existing Chrome session)
   LINKEDIN_EMAIL=your_email@example.com
   LINKEDIN_PASSWORD=your_password
   
   # OpenAI Configuration (for content filtering)
   OPENAI_API_KEY=your_openai_api_key_here
   ENABLE_CONTENT_FILTERING=true
   FILTER_BACKEND_JOBS=true
   
   # Scraping Configuration
   MAX_POSTS=100
   SCROLL_PAUSE_TIME=3
   PAGE_LOAD_TIMEOUT=30
   USE_EXISTING_PROFILE=true
   USE_EXISTING_SESSION=true
   
   # Output Configuration
   OUTPUT_FORMAT=json
   OUTPUT_FILE=linkedin_posts
   ```

## Usage

### Basic Usage

Run the scraper with default settings:

```bash
python linkedin_scraper.py
```

### Configuration Options

You can customize the scraper behavior by modifying the `.env` file:

| Variable | Description | Default |
|----------|-------------|---------|
| `LINKEDIN_EMAIL` | Your LinkedIn email | Required (if not using existing session) |
| `LINKEDIN_PASSWORD` | Your LinkedIn password | Required (if not using existing session) |
| `MAX_POSTS` | Maximum number of posts to scrape | 100 |
| `SCROLL_PAUSE_TIME` | Pause time between scrolls (seconds) | 3 |
| `PAGE_LOAD_TIMEOUT` | Page load timeout (seconds) | 30 |
| `USE_EXISTING_PROFILE` | Use existing Chrome profile | true |
| `USE_EXISTING_SESSION` | Use existing LinkedIn session | true |
| `OPENAI_API_KEY` | OpenAI API key for content filtering | Required for filtering |
| `ENABLE_CONTENT_FILTERING` | Enable AI-powered content filtering | false |
| `FILTER_BACKEND_JOBS` | Filter for backend job posts only | false |
| `OUTPUT_FORMAT` | Output format (json/csv) | json |
| `OUTPUT_FILE` | Base name for output file | linkedin_posts |

### Advanced Usage

You can also use the scraper programmatically:

```python
from linkedin_scraper import LinkedInScraper

# Create scraper instance
scraper = LinkedInScraper(headless=True)  # Set headless=True for background operation

# Run the scraper with Chrome profile (default)
scraper.run()

# Or run with custom settings
scraper.run(use_existing_profile=True, use_existing_session=True)
```

## Output

The scraper generates timestamped output files:

- **JSON Format**: `linkedin_posts_YYYYMMDD_HHMMSS.json`
- **CSV Format**: `linkedin_posts_YYYYMMDD_HHMMSS.csv`

### Sample Output Structure

```json
{
  "post_id": "1234567890",
  "author_name": "John Doe",
  "author_title": "Software Engineer at Tech Corp",
  "author_company": "Tech Corp",
  "post_content": "Excited to share our latest product launch! #innovation #tech",
  "post_time": "2024-01-15T10:30:00Z",
  "likes_count": 45,
  "comments_count": 12,
  "shares_count": 8,
  "post_url": "https://linkedin.com/posts/...",
  "hashtags": ["innovation", "tech"],
  "mentions": [],
  "media_type": "text",
  "media_url": "",
  "scraped_at": "2024-01-15T10:35:00.123456"
}
```

## Chrome Profile Support

The scraper now supports using your existing Chrome browser profile and session data, which provides several advantages:

### Benefits of Using Chrome Profile

- **No Manual Login**: Uses your existing LinkedIn session if you're already logged in
- **Bypasses 2FA**: Avoids two-factor authentication challenges
- **Maintains Session**: Preserves your existing login state
- **Faster Setup**: No need to enter credentials manually
- **More Reliable**: Reduces login-related errors

### How It Works

1. **Profile Detection**: Automatically finds your Chrome user data directory
2. **Session Check**: Attempts to use existing LinkedIn session first
3. **Fallback Login**: Falls back to credential-based login if needed
4. **Seamless Experience**: Works transparently in the background

### Configuration

Set these options in your `.env` file:
```env
USE_EXISTING_PROFILE=true    # Use your Chrome profile
USE_EXISTING_SESSION=true    # Try existing LinkedIn session first
```

### Supported Chrome Installations

- **Google Chrome** (Linux, macOS, Windows) - **Preferred**
- Chromium (Linux) - Fallback only
- Chrome-based browsers

## Important Notes

### Legal and Ethical Considerations

⚠️ **Important**: This tool is for educational and personal use only. Please ensure you:

- Comply with LinkedIn's Terms of Service
- Respect rate limits and don't overload their servers
- Use the data responsibly and in accordance with privacy laws
- Don't use this tool for commercial purposes without proper authorization

### Rate Limiting

The scraper includes built-in delays and rate limiting to be respectful to LinkedIn's servers:

- 3-second pause between scrolls
- 0.5-second delay between post extractions
- Configurable timeouts and limits

### Troubleshooting

#### Common Issues

1. **Login Failed**
   - Verify your credentials in the `.env` file
   - Check if you have 2FA enabled (may require additional setup)
   - Ensure your account isn't locked

2. **Chrome Driver Issues**
   - The scraper automatically downloads the correct ChromeDriver
   - Ensure Chrome browser is installed and up to date

3. **No Posts Found**
   - Check your LinkedIn feed is accessible
   - Verify you're logged in successfully
   - Try increasing `SCROLL_PAUSE_TIME` for slower connections

4. **Timeout Errors**
   - Increase `PAGE_LOAD_TIMEOUT` for slower connections
   - Check your internet connection
   - Try running with `headless=False` to see what's happening

#### Logs

Check the `linkedin_scraper.log` file for detailed information about the scraping process.

## File Structure

```
LinkedIn Scrapper/
├── linkedin_scraper.py      # Main scraper script
├── requirements.txt         # Python dependencies
├── config.env.example      # Configuration template
├── .env                    # Your configuration (create this)
├── README.md              # This file
└── linkedin_scraper.log   # Log file (created when running)
```

## Dependencies

- `selenium`: Web browser automation
- `webdriver-manager`: Automatic ChromeDriver management
- `beautifulsoup4`: HTML parsing
- `requests`: HTTP requests
- `pandas`: Data manipulation
- `python-dotenv`: Environment variable management
- `fake-useragent`: Random user agent generation

## Contributing

Feel free to submit issues, feature requests, or pull requests to improve this tool.

## Disclaimer

This tool is provided for educational purposes only. Users are responsible for ensuring their use complies with LinkedIn's Terms of Service and applicable laws. The authors are not responsible for any misuse of this tool.
