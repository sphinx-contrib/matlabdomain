function mustBeSize(value)
% MUSTBESIZE A validator in a namespace: error unless VALUE is not negative.
if value < 0
    error("shapes:negativeSize", "A size must not be negative.");
end
end
