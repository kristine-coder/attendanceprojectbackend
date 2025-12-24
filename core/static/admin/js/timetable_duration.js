/**
 * Timetable Duration Selector
 * Automatically calculates end time based on start time and duration
 */

(function() {
    'use strict';

    // Wait for DOM to be ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }

    function init() {
        const startTimeInput = document.querySelector('input[name="start_time"]');
        const durationSelect = document.querySelector('select[name="duration_hours"]');
        
        if (!startTimeInput || !durationSelect) {
            return; // Not on the timetable form
        }

        // Create end time display element
        createEndTimeDisplay();

        // Add event listeners
        startTimeInput.addEventListener('change', calculateAndDisplayEndTime);
        startTimeInput.addEventListener('input', calculateAndDisplayEndTime);
        durationSelect.addEventListener('change', calculateAndDisplayEndTime);

        // Calculate initial end time
        calculateAndDisplayEndTime();
    }

    function createEndTimeDisplay() {
        const durationField = document.querySelector('.field-duration_hours');
        if (!durationField) return;

        // Create a display element for the calculated end time
        const endTimeDisplay = document.createElement('div');
        endTimeDisplay.id = 'calculated-end-time';
        endTimeDisplay.className = 'end-time-display';
        endTimeDisplay.innerHTML = '<strong>End Time:</strong> <span id="end-time-value">--:--</span>';
        
        // Insert after the duration field
        durationField.parentNode.insertBefore(endTimeDisplay, durationField.nextSibling);
    }

    function calculateAndDisplayEndTime() {
        const startTimeInput = document.querySelector('input[name="start_time"]');
        const durationSelect = document.querySelector('select[name="duration_hours"]');
        const endTimeValueSpan = document.getElementById('end-time-value');

        if (!startTimeInput || !durationSelect || !endTimeValueSpan) {
            return;
        }

        const startTime = startTimeInput.value;
        const durationHours = parseInt(durationSelect.value);

        if (!startTime || !durationHours) {
            endTimeValueSpan.textContent = '--:--';
            return;
        }

        // Parse start time
        const [hours, minutes] = startTime.split(':').map(Number);
        
        // Create a date object for calculation
        const startDate = new Date();
        startDate.setHours(hours, minutes, 0, 0);
        
        // Add duration
        const endDate = new Date(startDate.getTime() + (durationHours * 60 * 60 * 1000));
        
        // Format end time
        const endHours = String(endDate.getHours()).padStart(2, '0');
        const endMinutes = String(endDate.getMinutes()).padStart(2, '0');
        const endTimeFormatted = `${endHours}:${endMinutes}`;
        
        // Display the end time
        endTimeValueSpan.textContent = endTimeFormatted;
        
        // Add visual feedback
        endTimeValueSpan.classList.add('calculated');
        setTimeout(() => {
            endTimeValueSpan.classList.remove('calculated');
        }, 300);
    }
})();

