import { useEffect, useState } from 'react';

const AnimatedCounter = ({ value = 0, duration = 900, suffix = '' }) => {
  const [display, setDisplay] = useState(0);

  useEffect(() => {
    const start = 0;
    const end = Number(value) || 0;
    if (end === 0) { setDisplay(0); return; }

    const startTime = performance.now();
    let frame;
    const tick = (now) => {
      const t = Math.min((now - startTime) / duration, 1);
      const eased = 1 - Math.pow(1 - t, 3);
      setDisplay(Math.round(start + (end - start) * eased));
      if (t < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [value, duration]);

  return <span>{display}{suffix}</span>;
};

export default AnimatedCounter;