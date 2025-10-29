import time
import logging
import functools
from typing import Dict, Any, Callable, Optional, Tuple

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('rag_performance')

# Simple in-memory cache
query_cache = {}
MAX_CACHE_SIZE = 100
CACHE_TTL = 3600  # 1 hour in seconds

def timed_execution(func: Callable) -> Callable:
    """
    Decorator to measure execution time of functions
    
    Args:
        func: The function to time
        
    Returns:
        Wrapped function with timing
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            execution_time = time.time() - start_time
            logger.debug(f"Function {func.__name__} executed in {execution_time:.4f} seconds")
            return result
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"Function {func.__name__} failed after {execution_time:.4f} seconds with error: {str(e)}")
            raise
    return wrapper

def cache_results(ttl: int = CACHE_TTL) -> Callable:
    """
    Decorator to cache function results
    
    Args:
        ttl: Time-to-live for cache entries in seconds
        
    Returns:
        Decorator function
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Create a cache key from function name and arguments
            cache_key = f"{func.__name__}:{str(args)}:{str(kwargs)}"
            
            # Check if we have a cached result
            if cache_key in query_cache:
                timestamp, result = query_cache[cache_key]
                if time.time() - timestamp < ttl:
                    logger.debug(f"Cache hit for {func.__name__}")
                    return result
            
            # No cache hit, execute the function
            result = func(*args, **kwargs)
            
            # Store in cache
            query_cache[cache_key] = (time.time(), result)
            
            # Prune cache if it's too large
            if len(query_cache) > MAX_CACHE_SIZE:
                # Remove oldest entries
                oldest_key = min(query_cache.keys(), key=lambda k: query_cache[k][0])
                query_cache.pop(oldest_key)
            
            return result
        return wrapper
    return decorator

def with_retry(max_retries: int = 3, delay: float = 0.5) -> Callable:
    """
    Decorator to retry functions on failure
    
    Args:
        max_retries: Maximum number of retry attempts
        delay: Delay between retries in seconds
        
    Returns:
        Decorator function
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            retries = 0
            last_exception = None
            
            while retries <= max_retries:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    retries += 1
                    if retries <= max_retries:
                        logger.warning(f"Retry {retries}/{max_retries} for {func.__name__} after error: {str(e)}")
                        time.sleep(delay * retries)  # Exponential backoff
                    else:
                        logger.error(f"Function {func.__name__} failed after {max_retries} retries with error: {str(e)}")
                        raise last_exception
        return wrapper
    return decorator

def timeout_handler(timeout: float = 2.0) -> Callable:
    """
    Decorator to handle function timeouts
    
    Args:
        timeout: Maximum execution time in seconds
        
    Returns:
        Decorator function
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            import signal
            
            def timeout_error(signum, frame):
                raise TimeoutError(f"Function {func.__name__} timed out after {timeout} seconds")
            
            # Set the timeout handler
            original_handler = signal.signal(signal.SIGALRM, timeout_error)
            signal.alarm(int(timeout))
            
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                # Reset the alarm and restore original handler
                signal.alarm(0)
                signal.signal(signal.SIGALRM, original_handler)
        return wrapper
    return decorator

def clear_cache() -> None:
    """Clear the query cache"""
    global query_cache
    query_cache = {}
    logger.info("Query cache cleared")

def get_cache_stats() -> Dict[str, Any]:
    """Get cache statistics"""
    return {
        "size": len(query_cache),
        "max_size": MAX_CACHE_SIZE,
        "hit_rate": 0.0,  # Would need to track hits/misses to calculate
        "oldest_entry_age": min([time.time() - timestamp for timestamp, _ in query_cache.values()]) if query_cache else 0
    }