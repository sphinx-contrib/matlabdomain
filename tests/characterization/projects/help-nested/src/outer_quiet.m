function outer_quiet(x)
    function inner(y)
    % INNER Help of the nested function, the first comment in the file.
        disp(y)
    end
inner(x)
end
