$(function() {
 
    $('#self-assign-btn').on('click', function(e) {
        e.preventDefault();
        const button = $(this);
        const assignUrl = button.data('userlist-url'); 
        const survey_id = button.data('report-id'); 

        if (confirm('Are you sure you wish to assign yourself to this enquiry?')) {
            $.post(assignUrl).done(function(response) {
                if (response.success) {
                    location.reload()
                }
            }).fail(function() {
                alert('An error occurred while communicating with the server.');
            });
        }
    });
});