// Email Generator for Django Admin
(function($) {
    'use strict';
    
    // Function to generate email locally (client-side)
    function generateEmailLocal(firstName, lastName) {
        if (!firstName || !lastName) {
            return '';
        }
        
        // Get first letter of first name and combine with last name
        var firstLetter = firstName[0].toLowerCase();
        var lastNameClean = lastName.toLowerCase().trim().replace(/[^a-z0-9]/g, '');
        
        // Generate base email username
        var baseUsername = firstLetter + lastNameClean;
        
        // Return the email
        return baseUsername + '@gmail.com';
    }
    
    // Function to generate email via API (for uniqueness checking)
    function generateEmailViaAPI(firstName, lastName, callback) {
        // Get CSRF token
        var csrftoken = $('[name=csrfmiddlewaretoken]').val() || 
                       $('input[name="csrfmiddlewaretoken"]').val() ||
                       getCookie('csrftoken');
        
        $.ajax({
            url: '/api/admin/generate-email/',
            method: 'POST',
            headers: {
                'X-CSRFToken': csrftoken,
                'Content-Type': 'application/json'
            },
            data: JSON.stringify({
                'first_name': firstName,
                'last_name': lastName
            }),
            success: function(response) {
                if (response.email && callback) {
                    callback(response.email);
                }
            },
            error: function(xhr) {
                // Fallback to local generation if API fails
                var email = generateEmailLocal(firstName, lastName);
                if (email && callback) {
                    callback(email);
                }
            }
        });
    }
    
    // Debounce function to limit API calls
    function debounce(func, wait) {
        var timeout;
        return function() {
            var context = this;
            var args = arguments;
            clearTimeout(timeout);
            timeout = setTimeout(function() {
                func.apply(context, args);
            }, wait);
        };
    }
    
    // Initialize when document is ready
    $(document).ready(function() {
        // Function to initialize email generator
        function initEmailGenerator() {
            // Check if we're on the add user page
            var pathname = window.location.pathname;
            var isAddPage = pathname.includes('/add/') || 
                           pathname.includes('/user/add/') ||
                           $('h1').first().text().toLowerCase().includes('add user');
            
            if (!isAddPage) {
                return;
            }
            
            // Find the fields
            var $emailField = $('#id_email');
            var $firstNameField = $('#id_first_name');
            var $lastNameField = $('#id_last_name');
            
            // Wait for fields to exist
            if (!$emailField.length || !$firstNameField.length || !$lastNameField.length) {
                setTimeout(initEmailGenerator, 200);
                return;
            }
            
            // Check if already initialized
            if ($emailField.siblings('.generate-email-btn').length > 0 || 
                $emailField.prev('.generate-email-btn').length > 0) {
                return;
            }
            
            // Find the email field's parent container
            var $emailContainer = $emailField.closest('p, div, td, .form-row');
            if ($emailContainer.length === 0) {
                $emailContainer = $emailField.parent();
            }
            
            // Create generate email button
            var $generateButton = $('<button>')
                .attr('type', 'button')
                .addClass('button generate-email-btn')
                .text('Generate Email')
                .css({
                    'margin-bottom': '10px',
                    'padding': '8px 20px',
                    'font-size': '14px',
                    'cursor': 'pointer',
                    'background-color': '#417690',
                    'color': 'white',
                    'border': 'none',
                    'border-radius': '4px',
                    'display': 'block'
                });
            
            // Insert button before email field
            $emailField.before($generateButton);
            
            // Function to update email
            var updateEmail = function(useAPI) {
                var firstName = $firstNameField.val().trim();
                var lastName = $lastNameField.val().trim();
                
                if (!firstName || !lastName) {
                    if (!useAPI) {
                        $emailField.val('');
                    }
                    return;
                }
                
                if (useAPI) {
                    // Use API for uniqueness checking
                    $generateButton.prop('disabled', true).text('Generating...');
                    generateEmailViaAPI(firstName, lastName, function(email) {
                        $emailField.val(email);
                        $emailField.removeClass('error');
                        $emailField.css('background-color', '#d4edda');
                        $generateButton.prop('disabled', false).text('Generate Email');
                        
                        setTimeout(function() {
                            $emailField.css('background-color', '#f0f0f0');
                        }, 1000);
                    });
                } else {
                    // Quick local generation for real-time updates
                    var email = generateEmailLocal(firstName, lastName);
                    $emailField.val(email);
                }
            };
            
            // Debounced version for API calls
            var debouncedUpdateEmail = debounce(function() {
                updateEmail(true);
            }, 500);
            
            // Button click handler
            $generateButton.on('click', function() {
                updateEmail(true);
            });
            
            // Auto-update on input
            $firstNameField.add($lastNameField).on('input keyup paste', function() {
                updateEmail(false);
                debouncedUpdateEmail();
            });
            
            // Update on blur
            $firstNameField.add($lastNameField).on('blur', function() {
                var firstName = $firstNameField.val().trim();
                var lastName = $lastNameField.val().trim();
                if (firstName && lastName) {
                    updateEmail(true);
                }
            });
            
            // Initial generation if names exist
            if ($firstNameField.val().trim() && $lastNameField.val().trim()) {
                updateEmail(true);
            }
        }
        
        // Start initialization
        initEmailGenerator();
    });
    
    // Helper function to get CSRF token from cookie
    function getCookie(name) {
        var cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            var cookies = document.cookie.split(';');
            for (var i = 0; i < cookies.length; i++) {
                var cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }
})(django.jQuery || jQuery);
