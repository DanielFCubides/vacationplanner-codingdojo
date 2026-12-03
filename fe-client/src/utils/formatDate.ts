const DATE_ONLY = /^(\d{4})-(\d{2})-(\d{2})$/;

// `new Date("YYYY-MM-DD")` is UTC midnight, which renders as the previous
// day west of UTC. Date-only values are calendar days, so read them as local.
const parseDate = (value: Date | string): Date => {
    if (typeof value === 'string') {
        const match = DATE_ONLY.exec(value);
        if (match) {
            const [, y, m, d] = match;
            return new Date(Number(y), Number(m) - 1, Number(d));
        }
    }
    return new Date(value);
};

// Local calendar day as YYYY-MM-DD (toISOString would give the UTC day).
const toLocalDateString = (date: Date = new Date()): string => {
    const pad = (n: number) => String(n).padStart(2, "0");
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
};

const formatDate = (date: Date | string) => {
    return parseDate(date).toLocaleDateString('en-US', {
        weekday: 'short',
        month: 'short',
        day: 'numeric',
    });
};

// For lists that span years.
const formatDateWithYear = (date: Date | string) => {
    return parseDate(date).toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
    });
};

// Nights from one calendar day to another; 0 while either is missing.
const nightsBetween = (checkIn: string, checkOut: string): number => {
    if (!checkIn || !checkOut) return 0;
    return Math.round((parseDate(checkOut).getTime() - parseDate(checkIn).getTime()) / (24 * 60 * 60 * 1000));
};

const formatTime = (date: Date | string) => {
    return parseDate(date).toLocaleTimeString('en-US', {
        hour: '2-digit',
        minute: '2-digit',
    });
};

export {formatDate, formatDateWithYear, formatTime, nightsBetween, parseDate, toLocalDateString};
