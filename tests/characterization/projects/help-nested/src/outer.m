function outer(x)
% OUTER Help of the outer function.
    function inner(y)
    % INNER Help of the nested function.
        disp(y)
    end
inner(x)
end
