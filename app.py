import asyncio
import logging
from datetime import datetime
import os
import streamlit as st
from crawl4ai import AsyncWebCrawler, CacheMode
from crawl4ai.async_configs import BrowserConfig, CrawlerRunConfig

# Setup logging
log_dir = 'logs'
os.makedirs(log_dir, exist_ok=True)
log_file = os.path.join(log_dir, f'crawl_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')

logger = logging.getLogger('crawl4ai_app')
logger.setLevel(logging.DEBUG)

# File handler for detailed logging
fh = logging.FileHandler(log_file)
fh.setLevel(logging.DEBUG)
fh_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
fh.setFormatter(fh_formatter)
logger.addHandler(fh)

# Set page title and configure layout
st.set_page_config(
    page_title="Website Structure Explorer & Content Scraper",
    layout="wide"
)

# Main title
st.title("Website Structure Explorer & Content Scraper")

# Description
st.markdown("""
This tool helps you analyze website structure and extract content using Crawl4AI.
Enter a URL below to get started.
""")

# URL input field
url = st.text_input(
    label="Enter Website URL",
    placeholder="e.g., https://www.example.com",
    help="Enter the full URL including http:// or https://"
)

def build_directory_structure(base_url: str, links: dict) -> dict:
    """
    Build a directory structure from crawled links.
    
    Args:
        base_url (str): The base URL that was crawled
        links (dict): Dictionary of internal/external links
        
    Returns:
        dict: Directory structure representation
    """
    from urllib.parse import urlparse
    structure = {}
    base_domain = urlparse(base_url).netloc
    
    # Process only internal links
    internal_links = links.get('internal', [])
    logger.info(f"Processing {len(internal_links)} internal links from {base_url}")
    
    for link in internal_links:
        if 'href' not in link:
            continue
            
        url = link['href']
        parsed = urlparse(url)
        
        # Only process URLs from the same domain
        if parsed.netloc and parsed.netloc != base_domain:
            continue
            
        # Get the path and clean it
        path = parsed.path.strip('/')
        if not path or path.startswith('#'):
            continue
            
        # Split path into parts
        parts = [p for p in path.split('/') if p]
        if not parts:
            continue
            
        logger.debug(f"Adding path: {'/'.join(parts)}")
        
        # Build tree structure
        current = structure
        for part in parts:
            if part not in current:
                current[part] = {}
            current = current[part]
    
    return structure

def format_directory_tree(structure: dict, prefix: str = '') -> str:
    """
    Format directory structure as a tree string.
    
    Args:
        structure (dict): Directory structure to format
        prefix (str): Prefix for current line
        
    Returns:
        str: Formatted tree string
    """
    output = []
    items = list(structure.items())
    
    for i, (name, subtree) in enumerate(items):
        is_last = i == len(items) - 1
        current_prefix = '└── ' if is_last else '├── '
        output.append(prefix + current_prefix + name)
        
        if subtree:  # If has children
            extension_prefix = '    ' if is_last else '│   '
            child_str = format_directory_tree(subtree, prefix + extension_prefix)
            output.append(child_str)
    
    return '\n'.join(output)

async def get_website_structure(url: str):
    """
    Retrieve and build the website directory structure using crawl4ai.
    
    Args:
        url (str): The URL to crawl
        
    Returns:
        tuple: (success, structure_text)
    """
    browser_config = BrowserConfig(headless=True)
    crawler_config = CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS
    )
    
    try:
        async with AsyncWebCrawler(config=browser_config) as crawler:
            logger.info("Starting crawl with configuration:")
            logger.info(f"Browser config: {browser_config}")
            logger.info(f"Crawler config: {crawler_config}")
            
            result = await crawler.arun(url=url, config=crawler_config)
            
            logger.info("\nCrawl result details:")
            logger.info(f"Success: {result.success}")
            logger.info(f"Result type: {type(result)}")
            logger.info(f"Available attributes: {dir(result)}")
            
            if result.success and hasattr(result, 'links'):
                logger.debug("\nLinks found:")
                logger.debug(result.links)
                
                structure = build_directory_structure(url, result.links)
                if structure:
                    tree_text = "Directory structure:\n" + format_directory_tree(structure)
                    logger.info("Successfully built directory structure")
                    return True, tree_text
                else:
                    logger.warning("No subdirectories found in links")
                    return False, "No subdirectories found in links"
            else:
                logger.error("Crawl was not successful or no links found")
                return False, "Crawl failed or no links found"
    except Exception as e:
        logger.error("Exception during crawl:")
        logger.error(f"Type: {type(e)}")
        logger.error(f"Message: {str(e)}")
        logger.error(f"Full details: {repr(e)}")
        return False, f"Error during crawl: {str(e)}"

# Process URL when entered
if url:
    st.write("Entered URL:", url)
    
    # Show progress message
    with st.spinner("Retrieving website structure..."):
        # Get website structure
        success, result = asyncio.run(get_website_structure(url))
        
        if success:
            st.code(result, language="text")
        else:
            st.error(result)
