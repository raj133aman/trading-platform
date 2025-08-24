// Simple test to verify market status logic
// This can be run in browser console for testing

const testMarketStatus = () => {
  // Helper to get London time
  const getLondonTime = () => {
    const now = new Date();
    const utc = now.getTime() + now.getTimezoneOffset() * 60000;
    
    // Check if we're in BST (British Summer Time)
    const startBST = new Date(now.getFullYear(), 2, 31);
    startBST.setDate(31 - (startBST.getDay() || 7) + 7);
    const endBST = new Date(now.getFullYear(), 9, 31);
    endBST.setDate(31 - (endBST.getDay() || 7));
    
    let offset = 0;
    if (now >= startBST && now < endBST) {
      offset = 1; // BST
    }
    
    return new Date(utc + 3600000 * offset);
  };

  // Helper to check if market is open
  const isMarketOpen = (londonTime) => {
    const day = londonTime.getDay();
    const hour = londonTime.getHours();
    const minute = londonTime.getMinutes();
    
    // Market closed on weekends
    if (day === 0 || day === 6) return false;
    
    // Market hours: 8:00 - 16:30 (4:30 PM)
    if (hour < 8) return false;
    if (hour === 16 && minute >= 30) return false;
    if (hour > 16) return false;
    
    return true;
  };

  const londonTime = getLondonTime();
  const isOpen = isMarketOpen(londonTime);
  
  console.log('Current London time:', londonTime.toLocaleString('en-GB', { timeZone: 'Europe/London' }));
  console.log('Market is open:', isOpen);
  console.log('Day of week:', londonTime.getDay());
  console.log('Hour:', londonTime.getHours());
  console.log('Minute:', londonTime.getMinutes());
  
  return { londonTime, isOpen };
};

// Run test
testMarketStatus(); 